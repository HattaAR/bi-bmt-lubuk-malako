"""Targeted history data/presentation/lazy tests; retire this run's test accounts."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from tests.test_history_trends import HistoryTrendsMySQLTests,TrendReadinessTests
    from tests.test_history_redesign import HistoryPresentationTests,HistoryRedesignMySQLTests
    from tests.test_page_motion import PageMotionTests
    from tests.mysql_support import get_test_connection,test_database_name
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in
        (HistoryPresentationTests,TrendReadinessTests,HistoryTrendsMySQLTests,PageMotionTests))
    suite.addTest(HistoryRedesignMySQLTests('test_detail_is_lazy_and_reopens_against_new_publication'))
    suite.addTest(HistoryRedesignMySQLTests('test_names_and_corrections_do_not_create_comparable_periods'))
    result=None;retired=[]
    try:result=unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        for cls in (HistoryTrendsMySQLTests,HistoryRedesignMySQLTests):
            name=getattr(cls,'db_name',None)
            if name:
                test_database_name(name)
                with get_test_connection(database=name) as c:
                    with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
                    c.commit();retired.append(name)
        output=ROOT/'docs/screenshots/history-redesign'
        (output/'unit-integration.json').write_text(json.dumps(dict(tests=result.testsRun if result else 0,
            failures=len(result.failures) if result else 1,errors=len(result.errors) if result else 1,
            skipped=len(result.skipped) if result else 0,test_account_databases_retired=len(retired)),indent=2))
    return 0 if result.wasSuccessful() and not result.skipped and retired else 1


if __name__=='__main__':raise SystemExit(main())
