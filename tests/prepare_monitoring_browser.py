"""Opt-in synthetic monitoring fixtures for app.py browser tests, never bi_bmt."""
import json
import os
from datetime import date
from pathlib import Path
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Dedicated test DB opt-in required.')
    ActiveKPIMySQLTests.setUpClass()
    fixture=ActiveKPIMySQLTests()
    stored=fixture.portfolio([(('L','KL','D','M')[i%4],'100000000',str(90000000-i*1000000),str((i%5)*1000000),i%2,(i//2)%2) for i in range(23)])
    with fixture.factory() as conn:
        with conn.cursor() as cursor:
            for year in (2023,2024,2025,2026,2027):
                value=date(year,1,1)
                cursor.execute('INSERT IGNORE INTO dim_tanggal VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
                               (year*10000+101,value,1,1,'Synthetic',1,year,value.isoweekday()))
            cursor.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',
                           (stored['dataset'],))
            for i,row in enumerate(cursor.fetchall()):
                maturity=[20250101,20270101,20260101,None,20230101][i%5]
                cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                               (20240101,maturity,row['active_fact_id']))
        conn.commit()
    user,username,password=AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps({'database':fixture.db_name,'user_id':user}))
    (root/'.login-browser-secret.json').write_text(json.dumps({'username':username,'password':password}))
    print('Synthetic monitoring fixtures ready in a new test DB. Credentials not printed.')


if __name__=='__main__':main()
