"""Entirely fictional boundary records for integration and official-browser fixture."""
from decimal import Decimal as D


def install_fixture(holder):
    # 13 same-sector contracts exercise pagination; last 5 exercise group boundaries.
    specifications=[('0','12','B','100','5',0,0)]*6+[
        ('9999999.99','12','M','200','0',0,0),
        ('10000000','6','B','300','30',1,0),
        ('50000000','6','M','400','40',1,0),
        ('50000000.01','12.5','X','500','50',0,0),
        ('0',None,None,'600','60',0,0),
        ('0','0','B','0','0',1,0),
        ('10000000','12','B','700','70',1,0),
        ('1000000','12','B','800','80',0,1),
        ('50000000.01','24','M','900','90',1,1)]
    stored=holder.portfolio([(('L','KL','D','M','OTHER')[i%5],n or '0',o,a,m,s) for i,(n,t,u,o,a,m,s) in enumerate(specifications)])
    with holder.factory() as c:
        with c.cursor() as q:
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(stored['dataset'],))
            ids=[r['active_fact_id'] for r in q.fetchall()]
            for identifier,(n,t,u,*_) in zip(ids,specifications):
                q.execute('UPDATE fact_pembiayaan_aktif SET original_principal=%s,recorded_tenor=%s,installment_unit_code=%s WHERE active_fact_id=%s',(D(n) if n else None,D(t) if t else None,u,identifier))
            q.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',('Usaha Fiktif A',stored['sectors'][0]))
            q.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',('',stored['sectors'][1]))
            q.execute('UPDATE dataset_versions SET report_name=%s WHERE dataset_version_id=%s',('Portofolio sintetis — tahap empat',stored['dataset']))
        c.commit()
    return stored
