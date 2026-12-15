"""Read-only helpers for reference dictionary fallback and duplicate publication checks."""

import json
from pathlib import Path

from src.database.connection import get_connection
from src.database.installment_schema import has_installment_column
from src.etl.active_candidate import active_content_digest_from_db_rows
from src.etl.historical import historical_content_digest


def load_db_reference_from_cursor(cursor, reference_id):
    """Load an existing reference dictionary version directly from an open cursor."""
    cursor.execute(
        """SELECT dataset_version_id, report_name, status, scope_description
           FROM dataset_versions
           WHERE dataset_version_id=%s AND dataset_kind='reference' AND status IN ('ready','published')""",
        (reference_id,),
    )
    version = cursor.fetchone()
    if not version:
        return None
    cursor.execute(
        """SELECT ds.sheet_name, s.source_file_id, s.stored_path, s.file_sha256, s.byte_size
           FROM dataset_sources ds JOIN source_files s USING (source_file_id)
           WHERE ds.dataset_version_id=%s AND ds.source_role='reference_dictionary'
           ORDER BY s.source_file_id LIMIT 1""",
        (reference_id,),
    )
    source = cursor.fetchone()
    if not source:
        return None
    cursor.execute(
        """SELECT marketing_code, marketing_name FROM dim_marketing
           WHERE reference_dataset_version_id=%s AND mapping_status='mapped'""",
        (reference_id,),
    )
    marketing = {row["marketing_code"]: row["marketing_name"] for row in cursor.fetchall()}
    cursor.execute(
        """SELECT sector_code, sector_name FROM dim_sektor
           WHERE reference_dataset_version_id=%s AND mapping_status='mapped'""",
        (reference_id,),
    )
    sectors = {row["sector_code"]: row["sector_name"] for row in cursor.fetchall()}
    reference_key = None
    if version.get("scope_description"):
        try:
            parsed = json.loads(version["scope_description"])
            if isinstance(parsed, dict):
                reference_key = parsed.get("reference_key") or parsed.get("ingestion_key")
        except (ValueError, TypeError):
            pass
    return {
        "reference_dataset_version_id": int(version["dataset_version_id"]),
        "report_name": version["report_name"],
        "marketing": marketing,
        "sectors": sectors,
        "source_file_id": int(source["source_file_id"]),
        "stored_path": Path(source["stored_path"]),
        "sheet_name": source["sheet_name"],
        "file_sha256": source["file_sha256"],
        "byte_size": int(source["byte_size"]),
        "reference_key": reference_key,
    }


def load_db_reference_fallback(*, connection_factory=get_connection):
    """Find the best available reference dictionary stored in the database (current active first)."""
    connection = connection_factory()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            cursor.execute("START TRANSACTION READ ONLY")
            cursor.execute(
                """SELECT p.reference_dataset_version_id AS ref_id
                   FROM current_publications cp
                   JOIN dataset_publications p ON p.publication_id=cp.publication_id
                   WHERE cp.dataset_kind='active' AND p.reference_dataset_version_id IS NOT NULL
                   LIMIT 1"""
            )
            row = cursor.fetchone()
            ref_id = row["ref_id"] if row else None
            if ref_id is None:
                cursor.execute(
                    """SELECT dataset_version_id AS ref_id
                       FROM dataset_versions
                       WHERE dataset_kind='reference' AND status IN ('ready','published')
                       ORDER BY dataset_version_id DESC LIMIT 1"""
                )
                row = cursor.fetchone()
                ref_id = row["ref_id"] if row else None
            result = load_db_reference_from_cursor(cursor, ref_id) if ref_id is not None else None
            connection.commit()
            return result
    except Exception:
        try:
            connection.rollback()
        except Exception:
            pass
        raise
    finally:
        connection.close()


def _parse_scope(raw):
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def _legacy_active_digests(cursor, dataset_version_id):
    has_inst = has_installment_column(cursor)
    inst_expr = "f.source_installment_principal" if has_inst else "NULL AS source_installment_principal"
    cursor.execute(
        f"""SELECT a.account_number, f.recorded_marketing_code, f.recorded_sector_code,
                   c.collectibility_code, f.recorded_collectibility_code,
                   f.original_principal, f.outstanding_principal, f.overdue_principal,
                   r.full_date AS realization_date, t.full_date AS maturity_date,
                   f.remaining_margin, f.recorded_margin, f.recorded_tenor,
                   f.installment_unit_code, f.contract_type_code,
                   f.financing_type_code, f.financing_subtype_code, {inst_expr}
            FROM fact_pembiayaan_aktif f
            JOIN dim_rekening a USING (account_id)
            JOIN dim_kolektibilitas c USING (collectibility_id)
            LEFT JOIN dim_tanggal r ON f.realization_date_key=r.date_key
            LEFT JOIN dim_tanggal t ON f.maturity_date_key=t.date_key
            WHERE f.dataset_version_id=%s""",
        (dataset_version_id,),
    )
    rows = cursor.fetchall()
    full_digest = active_content_digest_from_db_rows(rows, include_installment=True)
    core_digest = None
    if not has_inst or all(row.get("source_installment_principal") is None for row in rows):
        cursor.execute(
            """SELECT 1 FROM validation_findings
               WHERE dataset_version_id=%s AND rule_code='INSTALLMENT_STORAGE_UNAVAILABLE'
               LIMIT 1""",
            (dataset_version_id,),
        )
        if cursor.fetchone() is not None:
            core_digest = active_content_digest_from_db_rows(rows, include_installment=False)
    return full_digest, core_digest


def _legacy_historical_digest(cursor, dataset_version_id):
    cursor.execute(
        """SELECT realization_date, original_maturity_date, completion_date,
                  original_principal, date_issues
           FROM fact_pembiayaan_historis
           WHERE dataset_version_id=%s""",
        (dataset_version_id,),
    )
    rows = []
    for row in cursor.fetchall():
        parsed = dict(row)
        raw_issues = parsed.get("date_issues")
        if isinstance(raw_issues, str):
            try:
                parsed["date_issues"] = json.loads(raw_issues)
            except (ValueError, TypeError):
                parsed["date_issues"] = []
        rows.append(parsed)
    return historical_content_digest(rows)


def find_duplicate_publication(dataset_kind, *, file_sha256, content_sha256,
                               core_content_sha256=None, connection_factory=get_connection):
    """Detect whether uploaded data duplicates the currently live or a previous publication."""
    if dataset_kind not in ("active", "historical"):
        return None
    source_role = "active_primary" if dataset_kind == "active" else "historical_main"
    connection = connection_factory()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            cursor.execute("START TRANSACTION READ ONLY")
            cursor.execute(
                """SELECT p.publication_id, p.dataset_version_id, d.report_name,
                          d.scope_description,
                          (cp.publication_id IS NOT NULL) AS is_current,
                          s.file_sha256
                   FROM dataset_publications p
                   JOIN dataset_versions d ON d.dataset_version_id=p.dataset_version_id
                   LEFT JOIN current_publications cp
                          ON cp.publication_id=p.publication_id AND cp.dataset_kind=d.dataset_kind
                   LEFT JOIN dataset_sources ds
                          ON ds.dataset_version_id=d.dataset_version_id AND ds.source_role=%s
                   LEFT JOIN source_files s ON s.source_file_id=ds.source_file_id
                   WHERE d.dataset_kind=%s AND d.status='published'
                   ORDER BY is_current DESC, p.publication_id DESC""",
                (source_role, dataset_kind),
            )
            candidates = cursor.fetchall()
            match = None
            for row in candidates:
                scope = "current" if row["is_current"] else "previous"
                if file_sha256 and row.get("file_sha256") == file_sha256:
                    match = dict(
                        scope=scope,
                        publication_id=int(row["publication_id"]),
                        dataset_version_id=int(row["dataset_version_id"]),
                        report_name=row["report_name"],
                        matched_by="file_sha256",
                    )
                    break
                parsed_scope = _parse_scope(row.get("scope_description"))
                stored_content = parsed_scope.get("content_sha256")
                if stored_content:
                    if content_sha256 and stored_content == content_sha256:
                        match = dict(
                            scope=scope,
                            publication_id=int(row["publication_id"]),
                            dataset_version_id=int(row["dataset_version_id"]),
                            report_name=row["report_name"],
                            matched_by="content_sha256",
                        )
                        break
                    continue
                if not content_sha256:
                    continue
                if dataset_kind == "active":
                    full_digest, legacy_core = _legacy_active_digests(cursor, row["dataset_version_id"])
                    if full_digest == content_sha256 or (
                        legacy_core is not None and core_content_sha256 and legacy_core == core_content_sha256
                    ):
                        match = dict(
                            scope=scope,
                            publication_id=int(row["publication_id"]),
                            dataset_version_id=int(row["dataset_version_id"]),
                            report_name=row["report_name"],
                            matched_by="content_sha256",
                        )
                        break
                else:
                    if _legacy_historical_digest(cursor, row["dataset_version_id"]) == content_sha256:
                        match = dict(
                            scope=scope,
                            publication_id=int(row["publication_id"]),
                            dataset_version_id=int(row["dataset_version_id"]),
                            report_name=row["report_name"],
                            matched_by="content_sha256",
                        )
                        break
            connection.commit()
            return match
    except Exception:
        try:
            connection.rollback()
        except Exception:
            pass
        raise
    finally:
        connection.close()
