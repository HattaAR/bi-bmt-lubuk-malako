"""Scoped simulation math/data/UI tests; retire this run's synthetic accounts."""
import json
import argparse
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main(ui_only=False,return_state=False):
    from tests.test_simulation import SimulationMathTests,SimulationMySQLTests
    from tests.test_simulation_redesign import SimulationChartTests
    from tests.test_page_motion import PageMotionTests
    from tests.mysql_support import get_test_connection,test_database_name
    suite=(unittest.TestSuite([SimulationMySQLTests('test_ui_calculate_sync_reset_and_access'),
        unittest.defaultTestLoader.loadTestsFromTestCase(SimulationChartTests)]) if ui_only else
        unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in
        (SimulationMathTests,SimulationMySQLTests,SimulationChartTests,PageMotionTests)))
    if return_state:suite=unittest.TestSuite([SimulationMySQLTests('test_monitoring_state_survives_simulation_and_return')])
    result=None;retired=False
    try:result=unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        name=getattr(SimulationMySQLTests,'db_name',None)
        if name:
            test_database_name(name)
            with get_test_connection(database=name) as c:
                with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0')
                c.commit();retired=True
        output=ROOT/'docs/screenshots/simulation-redesign';output.mkdir(exist_ok=True,parents=True)
        (output/('return-state-test.json' if return_state else 'ui-component.json' if ui_only else 'unit-integration.json')).write_text(json.dumps(dict(tests=result.testsRun if result else 0,
            failures=len(result.failures) if result else 1,errors=len(result.errors) if result else 1,
            skipped=len(result.skipped) if result else 0,created_accounts_retired=retired),indent=2))
    return 0 if result.wasSuccessful() and not result.skipped and retired else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--ui-only',action='store_true');parser.add_argument('--return-state',action='store_true')
    args=parser.parse_args();raise SystemExit(main(args.ui_only,args.return_state))
