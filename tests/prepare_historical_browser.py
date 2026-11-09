"""Fresh, isolated historical fixture; no production load or publication."""
import json,os,tempfile
from pathlib import Path
from tests.test_historical import HistoricalMySQLTests,synthetic_candidate
from tests import test_active_kpis as active_fixtures


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS')!='1':raise SystemExit('Opt-in test DB required')
    HistoricalMySQLTests.setUpClass();fixture=HistoricalMySQLTests()
    active_fixtures.ActiveKPIMySQLTests.portfolio(fixture)
    with tempfile.TemporaryDirectory() as temp:
        from src.database.historical import load_historical
        result=load_historical(synthetic_candidate(Path(temp)/'synthetic.xls'),admin_id=fixture.actor,connection_factory=fixture.factory)
    user,username,password=fixture.user(('executive',))
    root=Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps(dict(database=fixture.db_name,user_id=user,admin_id=fixture.actor,candidate_id=result['dataset_version_id'])))
    (root/'.login-browser-secret.json').write_text(json.dumps(dict(username=username,password=password)))
    print('Synthetic history candidate ready in a fresh test DB; publication deferred to browser fixture stage.')


if __name__=='__main__':main()
