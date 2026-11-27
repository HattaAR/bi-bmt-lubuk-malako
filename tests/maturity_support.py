"""Synthetic dates/amounts, never a production mutation helper."""
from datetime import date,timedelta

DELTAS=(-366,-365,-181,-180,-91,-90,-61,-60,-31,-30,-1,0,1,30,31,60,61,90,91)

def install_fixture(holder):
    from tests.mysql_support import test_database_name
    test_database_name(holder.db_name)
    rows=[('L' if i%3==0 else ('KL','D','M','OTHER')[i%4],'120','100','0' if i%3==0 else '1',i%2,i%2) for i in range(19)]
    rows.extend([('L','100','100','0',0,0),('M','100','100','1',0,0),('L','100','0','0',0,0)])
    stored=holder.portfolio(rows);position=date(2024,3,1)
    with holder.factory() as c:
        with c.cursor() as q:
            q.execute('SELECT DATABASE() AS db');test_database_name(q.fetchone()['db'])
            q.execute("UPDATE dataset_versions SET report_name='Laporan sintetis Maret 2024',position_date=%s,position_date_status='confirmed' WHERE dataset_version_id=%s",(position,stored['dataset']))
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY source_row_number',(stored['dataset'],))
            ids=[r['active_fact_id'] for r in q.fetchall()]
            from src.database.active_candidates import _date_id
            realization=_date_id(q,date(2020,1,1))
            for fact,delta in zip(ids,DELTAS):
                maturity=_date_id(q,position+timedelta(days=delta))
                q.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',(realization,maturity,fact))
            invalid=_date_id(q,date(2019,1,1))
            q.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',(realization,invalid,ids[20]))
        c.commit()
    return stored
