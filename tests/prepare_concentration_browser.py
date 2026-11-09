"""Opt-in synthetic four-sector portfolio; all writes in a NEW test database."""
import json
import os
from pathlib import Path
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Dedicated test DB opt-in required.')
    ActiveKPIMySQLTests.setUpClass();fixture=ActiveKPIMySQLTests()
    amounts=[50000000]*12+[60000000]*5+[35000000]*2+[30000000]
    stored=fixture.portfolio([('M' if i%7==0 else 'KL' if i%5==0 else 'L','100000000',str(value),
                               '2000000' if i%7==0 else '1000000' if i%5==0 else '0',i%2,0) for i,value in enumerate(amounts)])
    with fixture.factory() as conn:
        with conn.cursor() as cursor:
            sectors=list(stored['sectors'])
            for code,name in (('2','Jasa'),('3','Lainnya')):
                cursor.execute('INSERT INTO dim_sektor(reference_dataset_version_id,sector_code,sector_name) VALUES(%s,%s,%s)',
                               (stored['reference'],code,name));sectors.append(cursor.lastrowid)
            for identifier,label in zip(sectors,('Pertanian/Perkebunan','Perdagangan','Jasa','Lainnya')):
                cursor.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',(label,identifier))
            for identifier,label in zip(stored['marketing'],('Marketing sintetis A','Marketing sintetis B')):
                cursor.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',(label,identifier))
            cursor.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(stored['dataset'],))
            for i,row in enumerate(cursor.fetchall()):
                sector=sectors[0 if i<12 else 1 if i<17 else 2 if i<19 else 3]
                cursor.execute('UPDATE fact_pembiayaan_aktif SET sector_id=%s WHERE active_fact_id=%s',(sector,row['active_fact_id']))
        conn.commit()
    user,username,password=AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps({'database':fixture.db_name,'user_id':user}))
    (root/'.login-browser-secret.json').write_text(json.dumps({'username':username,'password':password}))
    print('Synthetic concentration browser fixtures ready in a new test DB; credentials not printed.')


if __name__=='__main__':main()
