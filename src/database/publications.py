"""Preview, explicit publication, and atomic publication reactivation. No schema changes."""

import json
from src.database.connection import get_connection
from src.database.active_candidates import active_write_transaction
from src.database.active_portfolio import current_active_publication
from src.database.publication_checks import (
    PublicationError, capabilities, dataset_metadata, reference_id_for_candidate,
    require_admin, validate_for_publication, warning_summaries,
)
from src.etl.historical import READABLE_VERSIONS

REACTIVATABLE_KINDS = ("active", "historical")


def _inspect(cursor, dataset_id, published_by=None, *, lock=False):
    version = dataset_metadata(cursor, dataset_id, lock=lock)
    result = {"candidate": version, "reference": None, "reconciliation": None,
              "warnings": warning_summaries(cursor, [dataset_id]),
              "previous_publication": current_active_publication(cursor, lock=lock),
              "capabilities": capabilities(version["position_date"], version["position_date_status"]),
              "blockers": [], "data_valid": False, "can_publish": False}
    prepared = None
    try:
        reference_id = reference_id_for_candidate(cursor, dataset_id)
        reference = dataset_metadata(cursor, reference_id, lock=lock)
        result["reference"] = reference
        result["warnings"] = warning_summaries(cursor, [dataset_id, reference_id])
        prepared, result["reconciliation"] = validate_for_publication(cursor, version, reference, lock=lock)
        result["data_valid"] = True
    except PublicationError as error:
        result["blockers"].append({"code": error.code, "message": str(error)})
    cursor.execute("""SELECT COUNT(*) AS n FROM app_users u JOIN app_user_roles r USING(user_id)
        WHERE u.is_active=1 AND r.role_code=%s""", ("admin",))
    result["active_admin_count"] = cursor.fetchone()["n"]
    try:
        require_admin(cursor, published_by, lock=lock)
        result["published_by"] = published_by
    except PublicationError as error:
        result["blockers"].append({"code": error.code, "message": str(error)})
    result["can_publish"] = not result["blockers"]
    return result, prepared


def preview_active_candidate(dataset_id, *, published_by=None, connection_factory=get_connection):
    with connection_factory() as connection:
        with connection.cursor() as cursor:
            connection.rollback()
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            connection.begin()
            result, _ = _inspect(cursor, dataset_id, published_by)
            connection.rollback()
    result["mode"] = "preview"
    return result


def _set_current(cursor, publication_id, previous):
    if previous is None:
        cursor.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES(%s,%s)",
                       ("active", publication_id))
    else:
        cursor.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind=%s AND publication_id=%s",
                       (publication_id, "active", previous["publication_id"]))
        if cursor.rowcount != 1:
            raise PublicationError("CURRENT_CHANGED", "Pointer berubah saat publikasi; transaksi dibatalkan.")


_UNSPECIFIED=object()


def publish_active_candidate(dataset_id, published_by, *, connection_factory=get_connection, lock_timeout=10,
                             expected_current_publication_id=_UNSPECIFIED):
    with active_write_transaction(connection_factory=connection_factory, lock_timeout=lock_timeout) as cursor:
        require_admin(cursor, published_by, lock=True)
        preview, prepared = _inspect(cursor, dataset_id, published_by, lock=True)
        if preview["blockers"]:
            blocker = preview["blockers"][0]
            raise PublicationError(blocker["code"], blocker["message"])
        version, reference = preview["candidate"], preview["reference"]
        previous = preview["previous_publication"]
        if (expected_current_publication_id is not _UNSPECIFIED
            and (previous['publication_id'] if previous else None)!=expected_current_publication_id
            and (previous is None or previous['dataset_version_id']!=dataset_id)):
            raise PublicationError('PREVIEW_STALE','Publikasi aktif berubah sejak preview. Periksa preview terbaru sebelum menerbitkan.')
        cursor.execute("""SELECT publication_id,dataset_version_id,reference_dataset_version_id,
            published_by,published_at,previous_publication_id FROM dataset_publications
            WHERE dataset_version_id=%s FOR UPDATE""", (dataset_id,))
        publication = cursor.fetchone()
        reused = publication is not None
        if reused:
            if (version["status"] != "published"
                    or publication["reference_dataset_version_id"] != reference["dataset_version_id"]):
                raise PublicationError("PUBLICATION_INVALID", "Riwayat publikasi tidak konsisten; tidak ditimpa.")
        else:
            if version["status"] != "ready":
                raise PublicationError("CANDIDATE_NOT_READY", "Kandidat harus ready untuk publikasi baru.")
            cursor.execute("""INSERT INTO dataset_publications(dataset_version_id,reference_dataset_version_id,
                published_by,previous_publication_id) VALUES(%s,%s,%s,%s)""",
                (dataset_id, reference["dataset_version_id"], published_by,
                 previous["publication_id"] if previous else None))
            publication_id = cursor.lastrowid
            cursor.execute("UPDATE dataset_versions SET status='published' WHERE dataset_version_id=%s AND status='ready'",
                           (dataset_id,))
            if cursor.rowcount != 1:
                raise PublicationError("STATUS_CHANGED", "Status kandidat berubah; transaksi dibatalkan.")
            _set_current(cursor, publication_id, previous)
            cursor.execute("""SELECT publication_id,dataset_version_id,reference_dataset_version_id,
                published_by,published_at,previous_publication_id FROM dataset_publications
                WHERE publication_id=%s""", (publication_id,))
            publication = cursor.fetchone()
        prepared.verify_sources()
        current_id = publication["publication_id"] if not reused else previous["publication_id"] if previous else None
        result = {**publication, "reused": reused, "is_current": current_id == publication["publication_id"],
                  "capabilities": preview["capabilities"], "mode": "publish"}
    return result


def parse_reactivation_history(raw_notes):
    """Return recorded reactivation audit entries from dataset_publications.notes."""
    if not raw_notes or not isinstance(raw_notes, str):
        return []
    try:
        parsed = json.loads(raw_notes)
    except (ValueError, TypeError):
        return []
    if not isinstance(parsed, dict) or not isinstance(parsed.get("reactivations"), list):
        return []
    return [item for item in parsed["reactivations"] if isinstance(item, dict)]


def _append_reactivation_note(raw_notes, event):
    if raw_notes is None or (isinstance(raw_notes, str) and not raw_notes.strip()):
        payload = {"reactivations": [event]}
    else:
        try:
            parsed = json.loads(raw_notes)
        except (ValueError, TypeError):
            payload = {"legacy_notes": str(raw_notes), "reactivations": [event]}
        else:
            if isinstance(parsed, dict):
                history = list(parsed.get("reactivations")) if isinstance(parsed.get("reactivations"), list) else []
                history.append(event)
                payload = {**parsed, "reactivations": history}
            else:
                payload = {"legacy_notes": raw_notes, "reactivations": [event]}
    return json.dumps(payload, ensure_ascii=False)


def _set_current_for_kind(cursor, dataset_kind, publication_id, current_publication_id):
    if current_publication_id is None:
        cursor.execute(
            "INSERT INTO current_publications(dataset_kind,publication_id) VALUES(%s,%s)",
            (dataset_kind, publication_id),
        )
    else:
        cursor.execute(
            "UPDATE current_publications SET publication_id=%s WHERE dataset_kind=%s AND publication_id=%s",
            (publication_id, dataset_kind, current_publication_id),
        )
        if cursor.rowcount != 1:
            raise PublicationError("CURRENT_CHANGED", "Pointer publikasi berubah saat pengaktifan kembali; transaksi dibatalkan.")


def reactivate_publication(
    publication_id,
    admin_user_id,
    *,
    dataset_kind=None,
    expected_current_publication_id=_UNSPECIFIED,
    reason=None,
    connection_factory=get_connection,
    lock_timeout=10,
):
    """Atomically redirect current_publications to a previously published version.

    Never inserts a duplicate row into dataset_publications (which enforces UNIQUE on
    dataset_version_id) and never alters published fact rows or validation lineage.
    """
    if isinstance(publication_id, bool) or not isinstance(publication_id, int) or publication_id <= 0:
        raise PublicationError("PUBLICATION_INVALID", "ID publikasi target tidak valid.")
    if dataset_kind is not None and dataset_kind not in REACTIVATABLE_KINDS:
        raise PublicationError("KIND_UNSUPPORTED", "Pengaktifan kembali hanya didukung untuk pembiayaan aktif dan historis.")
    if expected_current_publication_id is not _UNSPECIFIED and expected_current_publication_id is not None:
        if (isinstance(expected_current_publication_id, bool)
                or not isinstance(expected_current_publication_id, int)
                or expected_current_publication_id <= 0):
            raise PublicationError("EXPECTED_CURRENT_INVALID", "ID publikasi aktif pembanding tidak valid.")
    if reason is None:
        clean_reason = None
    elif not isinstance(reason, str):
        raise PublicationError("REASON_INVALID", "Alasan pengaktifan kembali harus berupa teks.")
    else:
        clean_reason = reason.strip() or None
        if clean_reason and len(clean_reason) > 500:
            raise PublicationError("REASON_INVALID", "Alasan pengaktifan kembali maksimal 500 karakter.")

    with active_write_transaction(connection_factory=connection_factory, lock_timeout=lock_timeout) as cursor:
        require_admin(cursor, admin_user_id, lock=True)
        cursor.execute("SELECT display_name FROM app_users WHERE user_id=%s", (admin_user_id,))
        admin_row = cursor.fetchone()
        admin_name = admin_row["display_name"] if admin_row else None

        cursor.execute(
            """SELECT p.publication_id,p.dataset_version_id,p.reference_dataset_version_id,
                p.published_by,p.published_at,p.previous_publication_id,p.notes,
                d.dataset_kind,d.status,d.report_name,d.position_date,d.position_date_status,
                d.validation_rule_version,
                r.dataset_kind AS reference_kind,r.status AS reference_status
            FROM dataset_publications p
            JOIN dataset_versions d ON d.dataset_version_id=p.dataset_version_id
            LEFT JOIN dataset_versions r ON r.dataset_version_id=p.reference_dataset_version_id
            WHERE p.publication_id=%s FOR UPDATE""",
            (publication_id,),
        )
        target = cursor.fetchone()
        if not target:
            raise PublicationError("PUBLICATION_NOT_FOUND", "Publikasi target tidak ditemukan.")

        kind = target["dataset_kind"]
        if kind not in REACTIVATABLE_KINDS:
            raise PublicationError("KIND_UNSUPPORTED", "Pengaktifan kembali hanya didukung untuk pembiayaan aktif dan historis.")
        if dataset_kind is not None and kind != dataset_kind:
            raise PublicationError("KIND_MISMATCH", "Jenis data publikasi target tidak sesuai.")
        if target["status"] != "published":
            raise PublicationError("PUBLICATION_INVALID", "Versi target belum berstatus terpublikasi.")
        if kind == "active":
            if (target["reference_dataset_version_id"] is None
                    or target["reference_kind"] != "reference"
                    or target["reference_status"] not in {"ready", "published"}):
                raise PublicationError("REFERENCE_INVALID", "Versi kamus pada publikasi aktif target tidak valid.")
        elif kind == "historical":
            if target["validation_rule_version"] not in READABLE_VERSIONS:
                raise PublicationError("RULE_VERSION_UNSUPPORTED", "Versi aturan publikasi historis target tidak didukung dashboard.")

        cursor.execute(
            """SELECT cp.publication_id,p.dataset_version_id
            FROM current_publications cp
            LEFT JOIN dataset_publications p USING(publication_id)
            WHERE cp.dataset_kind=%s FOR UPDATE""",
            (kind,),
        )
        current = cursor.fetchone()
        current_pub_id = current["publication_id"] if current else None

        if expected_current_publication_id is not _UNSPECIFIED and current_pub_id != expected_current_publication_id:
            raise PublicationError(
                "CURRENT_CHANGED",
                "Publikasi aktif telah berubah sejak halaman dibuka. Muat ulang riwayat sebelum mengaktifkan kembali.",
            )
        if current_pub_id == target["publication_id"]:
            raise PublicationError("ALREADY_CURRENT", "Publikasi target sudah sedang digunakan di dashboard.")

        _set_current_for_kind(cursor, kind, target["publication_id"], current_pub_id)

        cursor.execute("SELECT UTC_TIMESTAMP() AS now_utc")
        now_utc = cursor.fetchone()["now_utc"]
        event = {
            "reactivated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "reactivated_by": admin_user_id,
            "reactivated_by_name": admin_name,
            "from_publication_id": current_pub_id,
            "from_dataset_version_id": current["dataset_version_id"] if current else None,
            "to_publication_id": target["publication_id"],
            "to_dataset_version_id": target["dataset_version_id"],
            "reason": clean_reason,
        }
        updated_notes = _append_reactivation_note(target["notes"], event)
        cursor.execute(
            "UPDATE dataset_publications SET notes=%s WHERE publication_id=%s",
            (updated_notes, target["publication_id"]),
        )
        if cursor.rowcount != 1:
            raise PublicationError("PUBLICATION_INVALID", "Catatan audit pengaktifan kembali gagal diperbarui.")

        return {
            "publication_id": target["publication_id"],
            "dataset_version_id": target["dataset_version_id"],
            "dataset_kind": kind,
            "report_name": target["report_name"],
            "reference_dataset_version_id": target["reference_dataset_version_id"],
            "previous_current_publication_id": current_pub_id,
            "previous_current_dataset_version_id": current["dataset_version_id"] if current else None,
            "reactivated_by": admin_user_id,
            "reactivated_by_name": admin_name,
            "reactivated_at": now_utc,
            "reason": clean_reason,
            "is_current": True,
            "mode": "reactivate",
        }
