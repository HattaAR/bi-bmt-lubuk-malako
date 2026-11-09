"""One published unknown-position report, one ready candidate; new test DB only."""
import json,os
from pathlib import Path
from tests import test_active_kpis as fixtures,test_auth_mysql as users


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Dedicated test DB required.')
    fixtures.ActiveKPIMySQLTests.setUpClass();fixture=fixtures.ActiveKPIMySQLTests();stored=fixture.portfolio()
    with fixture.factory() as c:
        with c.cursor() as cur:
            cur.execute('SELECT source_file_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s LIMIT 1',(stored['dataset'],));source=cur.fetchone()['source_file_id']
            cur.execute('UPDATE source_files SET original_filename=%s WHERE source_file_id=%s',('aktif-sintetis.xls',source))
            cur.execute('INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name) VALUES(%s,%s,%s,%s)',(stored['dataset'],source,'active_primary','SQLRESULT'))
            cur.execute("INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,mapping_version,validation_rule_version,status) VALUES('active','synthetic-ready-only','v1','v1','v1','ready')")
        c.commit()
    user,username,password=users.AuthMySQLTests.user(fixture,('executive',))
    root=Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps(dict(database=fixture.db_name,user_id=user)))
    (root/'.login-browser-secret.json').write_text(json.dumps(dict(username=username,password=password)))
    print('Synthetic report inventory and real test login prepared; credentials not printed.')


if __name__=='__main__':main()
