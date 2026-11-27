"""Stage-four composition: one publication and read-only transaction for all dimensions."""
from src.database.connection import get_connection
from src.database.active_portfolio import current_active_publication
from src.database.active_kpis import _validate_id,_dashboard_context,KPIDataError
from src.database.monitoring import JOINS
from src.services.concentration_groups import summarize


def get_concentration_analysis(*,marketing_id=None,sector_id=None,connection_factory=get_connection):
    for value in (marketing_id,sector_id):_validate_id(value)
    filters=dict(marketing_id=marketing_id,sector_id=sector_id)
    conn=connection_factory()
    try:
        conn.rollback()
        with conn.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY')
            publication=current_active_publication(q)
            context=_dashboard_context(q,publication)
            rows=[]
            if publication:
                where=['f.dataset_version_id=%s'];args=[publication['dataset_version_id']]
                for col,value in filters.items():
                    if value is not None:where.append('f.'+col+'=%s');args.append(value)
                q.execute('SELECT f.sector_id,s.sector_name,f.original_principal,f.recorded_tenor,f.installment_unit_code,'+
                    'f.outstanding_principal,f.overdue_principal,m.reference_dataset_version_id AS mr,s.reference_dataset_version_id AS sr '+
                    JOINS+' WHERE '+' AND '.join(where),args)
                rows=list(q.fetchall())
                if any(r['mr']!=publication['reference_dataset_version_id'] or r['sr']!=publication['reference_dataset_version_id'] for r in rows):
                    raise KPIDataError('Kamus tidak sesuai publikasi.')
            return dict(publication=publication,filters=filters,context=context,
                status='no_publication' if not publication else 'available' if rows else 'empty_selection',**summarize(rows))
    finally:
        try:conn.rollback()
        finally:conn.close()
