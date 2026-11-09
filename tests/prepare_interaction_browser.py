"""427 synthetic contracts, actual login; never modifies production."""
import json,os
from pathlib import Path
from tests import test_active_kpis as fixtures,test_auth_mysql as users
from src.database.active_review import financing_code


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Opt-in test database required')
    fixtures.ActiveKPIMySQLTests.setUpClass();fixture=fixtures.ActiveKPIMySQLTests()
    rows=[]
    for i in range(427):
        category=('L','KL','D','M')[i%4]
        rows.append((category,str(1000000+i*10000),str(800000+i*9000),str(1000+i*100 if i%7==0 else 0),i%2,(i//2)%2))
    stored=fixture.portfolio(rows)
    with fixture.factory() as c:
        with c.cursor() as cur:
            for i,identifier in enumerate(stored['marketing']):cur.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',('Marketing Uji '+chr(65+i),identifier))
            for i,identifier in enumerate(stored['sectors']):cur.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',('Sektor Uji '+chr(65+i),identifier))
            cur.execute('SELECT MIN(active_fact_id) AS id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s',(stored['dataset'],));fact=cur.fetchone()['id']
        c.commit()
    user,username,password=users.AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    config=dict(database=fixture.db_name,user_id=user,publication_id=stored['publication'],dataset=stored['dataset'],reference=stored['reference'],
                marketing=stored['marketing'],sectors=stored['sectors'],contracts=427,code=financing_code(stored['dataset'],fact))
    (root/'.interaction-browser-config.json').write_text(json.dumps(config))
    (root/'.interaction-browser-secret.json').write_text(json.dumps(dict(username=username,password=password)))
    print('427 synthetic contracts and real test login prepared; credentials not printed.')


if __name__=='__main__':main()
