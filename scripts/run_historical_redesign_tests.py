"""Run only historical redesign/classification/read and affected motion tests."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from tests.test_historical_redesign import HistoricalPresentationTests,HistoricalReadTests
    from tests.test_historical import HistoricalDateTests
    from tests.test_page_motion import PageMotionTests
    from tests.mysql_support import get_test_connection,test_database_name
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in
        (HistoricalPresentationTests,HistoricalReadTests,HistoricalDateTests,PageMotionTests))
    result=None;retired=False
    try:result=unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        name=getattr(HistoricalReadTests,'db_name',None)
        if name:
            test_database_name(name)
            with get_test_connection(database=name) as c:
                with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
                c.commit();retired=True
        output=ROOT/'docs/screenshots/historical-redesign';output.mkdir(exist_ok=True,parents=True)
        (output/'unit-integration.json').write_text(json.dumps(dict(tests=result.testsRun if result else 0,
            failures=len(result.failures) if result else 1,errors=len(result.errors) if result else 1,
            skipped=len(result.skipped) if result else 0,created_accounts_retired=retired),indent=2))
    return 0 if result.wasSuccessful() and not result.skipped and retired else 1


if __name__=='__main__':raise SystemExit(main())
