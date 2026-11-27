"""Targeted upload/CLI regressions; all writes restricted to new test databases."""
import io
import json
import os
from pathlib import Path
import sys
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]

if __name__=='__main__':
    from tests.mysql_support import create_test_database,get_test_connection
    db='bi_bmt_test_upload_redesign_'+uuid.uuid4().hex[:20]
    create_test_database(db)
    os.environ.update(BI_BMT_MYSQL_TESTS='1',BI_BMT_TEST_DB=db)
    names=['tests.test_admin_upload','tests.test_admin_upload_mysql','test_load_active_cli','test_publish_active_cli']
    log=io.StringIO()
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    out=ROOT/'docs/screenshots/admin-upload-redesign';out.mkdir(parents=True,exist_ok=True)
    (out/'tests.txt').write_text(log.getvalue(),encoding='utf-8')
    databases={db}
    module=sys.modules.get('tests.test_admin_upload_mysql')
    if module and getattr(module.AdminUploadMySQLTests,'db',None):databases.add(module.AdminUploadMySQLTests.db)
    for database in databases:
        with get_test_connection(database=database) as c:
            with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
            c.commit()
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),synthetic_accounts_retired=True)
    (out/'tests.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
    raise SystemExit(not result.wasSuccessful())
