"""One read-only published active snapshot, no account numbers or Excel access."""
from src.database.connection import get_connection
from src.database.active_portfolio import current_active_publication
from src.database.active_kpis import _validate_id,_dashboard_context,KPIDataError
from src.database.monitoring import JOINS,CATEGORY
from src.services.marketing_groups import summarize

def get_marketing_analysis(*,marketing_id=None,sector_id=None,connection_factory=get_connection):
    for v in (marketing_id,sector_id):_validate_id(v)
    filters=dict(marketing_id=marketing_id,sector_id=sector_id)
    c=connection_factory()
    try:
        c.rollback()
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY')
            publication=current_active_publication(q);context=_dashboard_context(q,publication);rows=[]
            if publication:
                where=['f.dataset_version_id=%s'];args=[publication['dataset_version_id']]
                for field,value in filters.items():
                    if value is not None:where.append('f.'+field+'=%s');args.append(value)
                q.execute('SELECT f.active_fact_id,f.marketing_id,m.marketing_name,m.marketing_code,m.mapping_status,'+
                    'f.outstanding_principal,f.overdue_principal,'+CATEGORY+' AS collectibility_code,'+
                    'm.reference_dataset_version_id AS mr,s.reference_dataset_version_id AS sr '+JOINS+' WHERE '+' AND '.join(where),args)
                rows=list(q.fetchall())
                if any(r['mr']!=publication['reference_dataset_version_id'] or r['sr']!=publication['reference_dataset_version_id'] for r in rows):
                    raise KPIDataError('Kamus tidak sesuai publikasi.')
            summary=summarize(rows)
            if not publication:summary['totals']=dict.fromkeys(summary['totals'])
            return dict(publication=publication,filters=filters,context=context,
                status='no_publication' if not publication else 'available' if rows else 'empty_selection',**summary)
    finally:
        try:c.rollback()
        finally:c.close()
