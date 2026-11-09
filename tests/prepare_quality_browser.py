"""Explicit opt-in setup for app.py browser checks; test DB and synthetic user only."""
import json
import os
from pathlib import Path
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests


def main():
    if os.getenv('BI_BMT_MYSQL_TESTS') != '1':
        raise SystemExit('Set BI_BMT_MYSQL_TESTS=1 and a dedicated BI_BMT_TEST_DB first.')
    ActiveKPIMySQLTests.setUpClass()
    fixture = ActiveKPIMySQLTests()
    fixture.portfolio([('L','4000000000','3214567890','0',0,0),
                       ('KL','2000000000','1812345678','7000000',0,1),
                       ('D','1000000000','720000000','0',1,0),
                       ('M','900000000','550000000','8000000',1,1)])
    user, username, password = AuthMySQLTests.user(fixture, ('executive',))
    root = Path(__file__).resolve().parent
    (root/'executive_visual_config.json').write_text(json.dumps({'database':fixture.db_name, 'user_id':user}))
    (root/'.login-browser-secret.json').write_text(json.dumps({'username':username,'password':password}))
    print('Isolated browser fixture prepared. No credentials printed; delete temporary secret after checks.')


if __name__ == '__main__':
    main()
