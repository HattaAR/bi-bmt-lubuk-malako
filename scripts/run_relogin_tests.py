"""Dedicated test databases only; never prints account secrets."""
import io
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/relogin-fix'

if __name__=='__main__':
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text())
    os.environ.update(BI_BMT_MYSQL_TESTS='1',BI_BMT_TEST_DB=test_database_name(cfg['database']))
    names=['tests.test_browser_sessions','tests.test_browser_relogin_ui','tests.test_auth_session',
           'tests.test_auth_mysql','tests.test_auth_ui','tests.test_runtime_launch']
    if '--routing-only' in sys.argv:names=['tests.test_auth_ui.AuthUITests.test_cross_role_relogin_leaves_previous_roles_page']
    focused='--focused' in sys.argv
    if focused:names=['tests.test_browser_sessions','tests.test_browser_relogin_ui']
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    for module_name,class_name in [('tests.test_auth_mysql','AuthMySQLTests'),('tests.test_auth_ui','AuthUITests')]:
        cls=getattr(sys.modules.get(module_name),class_name,None)
        name=getattr(cls,'db_name',None)
        if name:
            with get_test_connection(database=test_database_name(name)) as connection:
                with connection.cursor() as cursor:cursor.execute('UPDATE app_users SET is_active=0')
                connection.commit()
    stem='tests-focused' if focused else 'tests'
    (OUT/(stem+'.txt')).write_text(stream.getvalue(),encoding='utf-8')
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
    (OUT/(stem+'.json')).write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
    raise SystemExit(not result.wasSuccessful())
