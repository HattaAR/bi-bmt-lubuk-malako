"""Fresh guards and version pinning with leases, entirely in a new test DB."""
import os
import unittest
from unittest.mock import patch
from tests import test_active_kpis as active_fixtures,test_auth_mysql as auth_fixtures
from src.auth.session import establish_session,require_role,AuthenticationRequired
from src.auth.service import read_principal
from src.auth.actions import read_executive_kpis
from src.database.active_kpis import get_active_kpis
from src.database.active_portfolio import current_active_publication
from src.database.read_session import read_session


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB required')
class ReadSessionMySQLTests(unittest.TestCase):
    setUpClass=classmethod(active_fixtures.ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=active_fixtures.ActiveKPIMySQLTests.portfolio
    user=auth_fixtures.AuthMySQLTests.user

    def setUp(self):
        self.stored=self.portfolio()
        self.user_id,_,_=self.user(('executive',))
        self.env=patch.dict(os.environ,{'DB_NAME':self.db_name})
        self.env.start();self.addCleanup(self.env.stop)
        self.state={}
        establish_session(self.state,read_principal(self.user_id,connection_factory=self.factory))

    def test_action_keeps_fresh_guards_and_one_physical_read_connection(self):
        from src.database import connection
        original=connection._new_connection
        with patch.object(connection,'_new_connection',wraps=original) as create:
            with read_session():
                first=read_executive_kpis(self.state,include_context=True)
                second=read_executive_kpis(self.state,include_context=True)
            self.assertEqual(create.call_count,1)
        self.assertEqual(first['kpis'],second['kpis'])
        self.assertEqual(first['kpis']['active_contracts'],4)

    def test_role_revocation_is_seen_on_next_guard_in_the_same_render(self):
        with read_session():
            require_role(self.state,'executive')
            with self.factory() as c:
                with c.cursor() as q:q.execute('DELETE FROM app_user_roles WHERE user_id=%s',(self.user_id,))
                c.commit()
            with self.assertRaises(AuthenticationRequired):require_role(self.state,'executive')
        self.assertEqual(self.state,{})

    def test_publication_switch_preserves_inflight_snapshot_then_refreshes(self):
        previous=self.stored
        def change(cursor):
            pinned=current_active_publication(cursor)
            self.portfolio([('L','100','77','0',0,0)])
            return pinned
        with read_session():
            with patch('src.database.active_kpis.current_active_publication',side_effect=change):
                first=get_active_kpis(include_context=True)
            second=get_active_kpis(include_context=True)
        self.assertEqual(first['publication']['publication_id'],previous['publication'])
        self.assertEqual(first['kpis']['active_contracts'],4)
        self.assertEqual(first['context']['marketing'][0]['id'],previous['marketing'][0])
        self.assertNotEqual(first['publication']['publication_id'],second['publication']['publication_id'])
        self.assertEqual(second['kpis']['active_contracts'],1)
        self.assertEqual(str(second['kpis']['outstanding_principal']),'77.00')
