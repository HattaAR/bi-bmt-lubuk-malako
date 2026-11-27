"""Read-only authorized caller service: one pointer, scope, dictionary and snapshot."""
from src.database.connection import get_connection
from src.database.active_portfolio import current_active_publication
from src.database.active_kpis import _validate_id,_dashboard_context,KPIDataError
from src.database.monitoring import JOINS,CATEGORY
from src.services.maturity import summarize,confirmed_position


def get_maturity(*,marketing_id=None,sector_id=None,connection_factory=get_connection):
    for value in (marketing_id,sector_id):_validate_id(value)
    filters=dict(marketing_id=marketing_id,sector_id=sector_id)
    c=connection_factory()
    try:
        c.rollback()
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY')
            p=current_active_publication(q)
            context=_dashboard_context(q,p)
            rows=[]
            if confirmed_position(p):
                where=['f.dataset_version_id=%s'];args=[p['dataset_version_id']]
                for col,value in filters.items():
                    if value is not None:where.append('f.'+col+'=%s');args.append(value)
                q.execute('SELECT f.outstanding_principal,t.full_date AS maturity_date,r.full_date AS realization_date,'+
                    CATEGORY+' AS collectibility_code,m.reference_dataset_version_id AS mr,s.reference_dataset_version_id AS sr '+
                    JOINS+' WHERE '+' AND '.join(where),args)
                rows=list(q.fetchall())
                if any(row['mr']!=p['reference_dataset_version_id'] or row['sr']!=p['reference_dataset_version_id'] for row in rows):
                    raise KPIDataError('Kamus fakta tidak sesuai publikasi.')
            return dict(publication=p,filters=filters,context=context,**summarize(rows,p))
    finally:
        try:c.rollback()
        finally:c.close()
