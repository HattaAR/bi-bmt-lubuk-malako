"""Read-only active-report inventory. Publication events are never position trends."""
from itertools import combinations

from src.database.connection import get_connection
from src.database.active_kpis import KPIDataError, _aggregate_groups, _summarize
from src.database.active_portfolio import current_active_publication
from src.database.trend_comparison import (
    approved_pairs, compare_snapshots, confirmed, matching_definitions,
    pair_has_independent_sources, published_positions, test_evidence,
)


def assess_readiness(reports):
    dated = [r for r in reports if confirmed(r)]
    positions = {r['position_date'] for r in dated}
    pairs = [(a, b) for a, b in combinations(dated, 2) if a['position_date'] != b['position_date']]
    sourced = [(a, b) for a, b in pairs if a['source_hashes'] and b['source_hashes']]
    independent = [(a, b) for a, b in sourced if pair_has_independent_sources(a, b)]
    consistent = any(matching_definitions(a, b) for a, b in independent)
    if not reports:reason='no_publication'
    elif len(positions)<2:reason='insufficient_confirmed_positions'
    elif not sourced:reason='source_identity_missing'
    elif not independent:reason='repeated_source'
    elif not consistent:reason='definitions_unverified'
    else:reason='scope_unverified'
    return dict(available=False,reason=reason,published_reports=len(reports),distinct_confirmed_positions=len(positions),
                unknown_positions=len(reports)-len(dated),scope_verified=False,
                definition_versions_consistent=len(positions)<2 or consistent)


def _compare(cursor, pair):
    snapshots = []
    filters = {"marketing_id": None, "sector_id": None}
    for report in pair:
        groups = _aggregate_groups(cursor, report, filters)
        if any(g[field] is None for g in groups
               for field in ("original_principal", "outstanding_principal", "overdue_principal")):
            raise KPIDataError("Nominal laporan belum lengkap.")
        snapshots.append(_summarize(report, filters, groups))
    return compare_snapshots(*snapshots)


def get_history_trends(*, early_id=None, late_id=None, connection_factory=get_connection):
    connection=connection_factory()
    try:
        connection.rollback()
        with connection.cursor() as cursor:
            cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');cursor.execute('START TRANSACTION READ ONLY')
            current=current_active_publication(cursor)
            cursor.execute('''SELECT d.dataset_version_id,d.report_name,d.status,d.created_at,d.position_date,d.position_date_status,
                d.export_date,d.export_period_text,d.scope_description,d.schema_version,d.mapping_version,d.validation_rule_version,
                p.publication_id,p.published_at,p.previous_publication_id,p.reference_dataset_version_id,
                (SELECT COUNT(*) FROM fact_pembiayaan_aktif f WHERE f.dataset_version_id=d.dataset_version_id) AS contracts
                FROM dataset_versions d LEFT JOIN dataset_publications p USING(dataset_version_id)
                WHERE d.dataset_kind=%s ORDER BY d.created_at DESC,d.dataset_version_id DESC''',('active',))
            inventory=list(cursor.fetchall())
            by_id={r['dataset_version_id']:r for r in inventory}
            for row in inventory:row.update(sources=[],source_hashes=[])
            if inventory:
                placeholders=','.join(['%s']*len(inventory))
                cursor.execute('''SELECT ds.dataset_version_id,s.original_filename,s.uploaded_at,s.file_sha256,ds.sheet_name
                    FROM dataset_sources ds JOIN source_files s USING(source_file_id)
                    WHERE ds.dataset_version_id IN ('''+placeholders+''') AND ds.source_role=%s
                    ORDER BY ds.dataset_version_id,s.source_file_id,ds.sheet_name''',(*by_id,'active_primary'))
                for source in cursor.fetchall():
                    row=by_id[source['dataset_version_id']]
                    row['sources'].append(dict(filename=source['original_filename'],sheet=source['sheet_name'],uploaded_at=source['uploaded_at']))
                    row['source_hashes'].append(source['file_sha256'])
            reports=[r for r in inventory if r['publication_id'] is not None]
            if any(r['status']!='published' for r in reports):raise ValueError('Status riwayat publikasi tidak konsisten.')
            position_versions = {r["publication_id"] for r in published_positions(reports, current).values()}
            ready = assess_readiness(reports)
            candidates = approved_pairs(reports, current, test_evidence(cursor)) if ready['distinct_confirmed_positions'] >= 2 else {}
            if candidates:
                ready.update(available=True, reason=None, scope_verified=True)
            comparison = None
            comparison_error = False
            if type(early_id) is int and type(late_id) is int and (early_id, late_id) in candidates:
                try:
                    comparison = _compare(cursor, candidates[early_id, late_id])
                except KPIDataError:
                    comparison_error = True
            return dict(current=current, reports=reports, inventory=inventory, readiness=ready,
                        position_versions=position_versions, pairs=list(candidates),
                        comparison=comparison, comparison_error=comparison_error)
    finally:
        try:connection.rollback()
        finally:connection.close()
