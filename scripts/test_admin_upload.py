"""Focused admin and affected ETL/auth regressions; provisions a fresh test DB."""
from pathlib import Path
import os
import sys
import unittest
import uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))

if __name__=='__main__':
    from tests.mysql_support import create_test_database
    db='bi_bmt_test_admin_reg_'+uuid.uuid4().hex[:25]
    create_test_database(db);os.environ['BI_BMT_MYSQL_TESTS']='1';os.environ['BI_BMT_TEST_DB']=db
    names=['tests.test_admin_upload','tests.test_admin_upload_mysql.AdminUploadMySQLTests.test_app_reruns_do_not_repeat_etl_and_input_edit_invalidates_results',
           'test_active_candidate','test_active_candidate_mysql','test_active_publications',
           *['tests.test_auth_ui.AuthUITests.'+n for n in ('test_admin_navigation_actions_and_logout',
             'test_executive_and_explicit_dual_role_navigation','test_expiry_revocation_and_independent_sessions',
             'test_direct_page_execution_has_its_own_guard','test_role_removed_after_render_blocks_action',
             'test_database_failure_invalidates_session_without_driver_output')]]
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    raise SystemExit(0 if result.wasSuccessful() else 1)
