"""Targeted read-only history, guard/UI and shared Upload regression."""
import io
import json
import os
from pathlib import Path
import sys
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]

if __name__=='__main__':
    from tests.mysql_support import create_test_database,get_test_connection
    db='bi_bmt_test_hist_redesign_'+uuid.uuid4().hex[:20];create_test_database(db)
    os.environ.update(BI_BMT_MYSQL_TESTS='1',BI_BMT_TEST_DB=db)
    names=['tests.test_upload_history','tests.test_upload_history_ui',
           'tests.test_admin_upload_mysql.AdminUploadMySQLTests.test_app_reruns_do_not_repeat_etl_and_input_edit_invalidates_results',
           'tests.test_auth_ui.AuthUITests.test_admin_navigation_actions_and_logout',
           'tests.test_auth_ui.AuthUITests.test_direct_page_execution_has_its_own_guard']
    final_ui='--final-ui' in sys.argv
    if final_ui:names=['tests.test_admin_history_redesign','tests.test_upload_history_ui']
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    out=ROOT/'docs/screenshots/admin-history-redesign'
    stem='tests-final-ui' if final_ui else 'tests'
    (out/(stem+'.txt')).write_text(stream.getvalue(),encoding='utf-8')
    for module_name,class_name in [('tests.test_upload_history','UploadHistoryTests'),('tests.test_upload_history_ui','UploadHistoryUITests'),('tests.test_admin_upload_mysql','AdminUploadMySQLTests')]:
        module=sys.modules.get(module_name);database=getattr(getattr(module,class_name,None),'db',None)
        if database:
            with get_test_connection(database=database) as c:
                with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
                c.commit()
    with get_test_connection(database=db) as c:
        with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
        c.commit()
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),test_users_retired=True)
    (out/(stem+'.json')).write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
    raise SystemExit(not result.wasSuccessful())
