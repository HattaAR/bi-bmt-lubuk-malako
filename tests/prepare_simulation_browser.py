"""Synthetic active contracts and real Argon2id test login; no production writes."""
import json,os
from pathlib import Path
from tests import test_active_kpis as fixtures,test_auth_mysql as users
from src.database.active_review import financing_code


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Opt-in test database required.')
    fixtures.ActiveKPIMySQLTests.setUpClass();fixture=fixtures.ActiveKPIMySQLTests()
    stored=fixture.portfolio([('M','20000000','10000001.01','2000000',0,0),('L','100','0','0',1,0),('KL','100','27.03','1',1,1),('D','100','100.00','5',0,1)])
    with fixture.factory() as c:
        with c.cursor() as cur:
            for identifier,label in zip(stored['marketing'],('Marketing Uji A','Marketing Uji B')):
                cur.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',(label,identifier))
            cur.execute('SELECT active_fact_id,outstanding_principal FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(stored['dataset'],))
            rows=cur.fetchall()
        c.commit()
    user,username,password=users.AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    cfg=dict(database=fixture.db_name,user_id=user,publication_id=stored['publication'],code=financing_code(stored['dataset'],rows[0]['active_fact_id']),
             zero_code=financing_code(stored['dataset'],rows[1]['active_fact_id']),principal=str(rows[0]['outstanding_principal']))
    (root/'executive_visual_config.json').write_text(json.dumps(cfg))
    (root/'.login-browser-secret.json').write_text(json.dumps(dict(username=username,password=password)))
    print('Synthetic simulation browser contracts and login prepared in a fresh test DB. Credentials not printed.')


if __name__=='__main__':main()
