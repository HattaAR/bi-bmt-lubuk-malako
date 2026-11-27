"""Focused auth regressions; all account writes use dedicated test databases."""
import io
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

if __name__=='__main__':
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((ROOT/'docs/screenshots/refresh-session/fixture.json').read_text())
    os.environ.update(BI_BMT_MYSQL_TESTS='1',BI_BMT_TEST_DB=test_database_name(cfg['database']))
    names=['tests.test_browser_sessions','tests.test_runtime_launch','tests.test_auth_session',
           'tests.test_auth_mysql','tests.test_auth_ui']
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    for module_name,class_name in [('tests.test_auth_mysql','AuthMySQLTests'),('tests.test_auth_ui','AuthUITests')]:
        cls=getattr(sys.modules.get(module_name),class_name,None)
        name=getattr(cls,'db_name',None)
        if name:
            with get_test_connection(database=test_database_name(name)) as connection:
                with connection.cursor() as cursor:cursor.execute('UPDATE app_users SET is_active=0')
                connection.commit()
    output=ROOT/'docs/screenshots/refresh-session'
    (output/'tests.txt').write_text(stream.getvalue(),encoding='utf-8')
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
    (output/'tests.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
    raise SystemExit(not result.wasSuccessful())
