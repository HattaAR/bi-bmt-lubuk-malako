"""Targeted methodology evidence/UI/lazy/guard checks; test account cleanup."""
import json
import argparse
import io
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main(missing_only=False):
    from tests.test_methodology import MethodologyEvidenceTests,MethodologyMySQLTests
    from tests.test_methodology_redesign import MethodologyPresentationTests,MethodologyLazyTests
    from tests.test_page_motion import PageMotionTests
    from tests.test_auth_actions import ProtectedActionTests
    from tests.mysql_support import get_test_connection,test_database_name
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in
        (MethodologyEvidenceTests,MethodologyPresentationTests,MethodologyMySQLTests,
         MethodologyLazyTests,PageMotionTests,ProtectedActionTests))
    if missing_only:suite=unittest.TestSuite([MethodologyMySQLTests('test_missing_publication_and_safe_database_failure')])
    result=None;retired=[]
    stream=io.StringIO()
    try:result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    finally:
        for cls in (MethodologyMySQLTests,MethodologyLazyTests):
            name=getattr(cls,'db_name',None)
            if name:
                test_database_name(name)
                with get_test_connection(database=name) as c:
                    with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
                    c.commit();retired.append(name)
        out=ROOT/'docs/screenshots/methodology-redesign'
        (out/('unit-missing.json' if missing_only else 'unit-integration.json')).write_text(json.dumps(dict(tests=result.testsRun if result else 0,
            failures=len(result.failures) if result else 1,errors=len(result.errors) if result else 1,
            skipped=len(result.skipped) if result else 0,test_account_databases_retired=len(retired)),indent=2))
        (out/('unit-missing.log' if missing_only else 'unit-integration.log')).write_text(stream.getvalue(),encoding='utf-8')
    print('Targeted checks:',result.testsRun,'tests,',len(result.failures),'failures,',len(result.errors),'errors.')
    for _,error in result.failures+result.errors:print(error.split(' not found in ')[0][-800:])
    return 0 if result.wasSuccessful() and not result.skipped and retired else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--missing-only',action='store_true')
    raise SystemExit(main(parser.parse_args().missing_only))
