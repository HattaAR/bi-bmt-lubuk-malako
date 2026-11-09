"""Opt-in synthetic four-marketing fixture; no production accounts or writes."""
import json
import os
from pathlib import Path
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Dedicated test DB opt-in required.')
    ActiveKPIMySQLTests.setUpClass();fixture=ActiveKPIMySQLTests()
    rows=[]
    for m,unit in enumerate((10000000,7000000,5000000,3000000)):
        for j in range(5):
            category='M' if j==m else 'L'
            rows.append((category,'100000000',str(unit*(5-j)),str(unit//10 if j==m else 0),m%2,j%2))
    stored=fixture.portfolio(rows)
    with fixture.factory() as conn:
        with conn.cursor() as cur:
            ids=list(stored['marketing'])
            for code in ('2','3'):
                cur.execute('INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name) VALUES(%s,%s,%s)',(stored['reference'],code,'Synthetic'))
                ids.append(cur.lastrowid)
            for identifier,label in zip(ids,('Marketing Uji A','Marketing Uji B','Marketing Uji C','Marketing Uji D')):
                cur.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',(label,identifier))
            for identifier,label in zip(stored['sectors'],('Sektor Uji I','Sektor Uji II')):
                cur.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',(label,identifier))
            cur.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(stored['dataset'],))
            for i,row in enumerate(cur.fetchall()):
                cur.execute('UPDATE fact_pembiayaan_aktif SET marketing_id=%s WHERE active_fact_id=%s',(ids[i//5],row['active_fact_id']))
        conn.commit()
    user,username,password=AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps({'database':fixture.db_name,'user_id':user}))
    (root/'.login-browser-secret.json').write_text(json.dumps({'username':username,'password':password}))
    from src.database.concentration import get_concentration
    (root/'marketing-browser-expected.log').write_text(json.dumps(get_concentration(group_by='marketing',connection_factory=fixture.factory),default=str))
    print('Four synthetic marketing portfolios prepared in a new test DB; no credentials printed.')


if __name__=='__main__':main()
