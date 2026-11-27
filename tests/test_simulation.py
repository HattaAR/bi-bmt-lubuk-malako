from datetime import date
from decimal import Decimal
import unittest
import os
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from tests import test_active_kpis as active_fixtures,test_auth_mysql as auth_fixtures


class SimulationMathTests(unittest.TestCase):
    def test_rounding_and_total_including_tiny_and_zero(self):
        from src.services.simulation import simulate_principal
        for amount,n in ((Decimal('100.00'),3),(Decimal('.02'),4),(Decimal('0.00'),12),(Decimal('999999999999.99'),36)):
            r=simulate_principal(amount,n,date(2024,1,31))
            self.assertEqual(sum(p['principal'] for p in r['schedule']),amount)
            self.assertEqual(r['schedule'][-1]['balance'],0)
            self.assertTrue(all(p['principal']>=0 and p['balance']>=0 for p in r['schedule']))
        r=simulate_principal(Decimal(100),3,date(2024,1,31))
        self.assertEqual([p['principal'] for p in r['schedule']],[Decimal('33.33'),Decimal('33.33'),Decimal('33.34')])

    def test_month_anchor_leap_year_and_end_of_month(self):
        from src.services.simulation import simulate_principal
        for start,expected in ((date(2024,1,31),[date(2024,1,31),date(2024,2,29),date(2024,3,31)]),
            (date(2023,1,30),[date(2023,1,30),date(2023,2,28),date(2023,3,30)]),
            (date(2024,2,29),[date(2024,2,29),date(2024,3,31),date(2024,4,30)])):
            self.assertEqual([p['date'] for p in simulate_principal(Decimal(1),3,start)['schedule']],expected)

    def test_invalid_inputs(self):
        from src.services.simulation import simulate_principal
        for amount,n,start in ((Decimal(-1),2,date(2024,1,1)),(1.0,2,date(2024,1,1)),(Decimal('NaN'),2,date(2024,1,1)),
                              (Decimal('.001'),2,date(2024,1,1)),(Decimal(1),0,date(2024,1,1)),(Decimal(1),True,date(2024,1,1)),
                              (Decimal(1),2,None),(Decimal('1e100'),2,date(2024,1,1)),(Decimal(1),36,date(9999,12,1))):
            with self.assertRaises(ValueError):simulate_principal(amount,n,start)

    def test_comparison_is_only_between_simulated_principal_options(self):
        from src.services.simulation import compare_scenarios
        r=compare_scenarios(Decimal('100.01'),7,date(2024,1,31))
        self.assertEqual([p['months'] for p in r],[6,7,12,18])
        self.assertTrue(all(p['total_principal']==Decimal('100.01') for p in r))
        self.assertEqual(sum(p['selected'] for p in r),1)
        self.assertEqual(r[0]['relative_percent'],100)
        self.assertTrue(all(p['relative_percent'] is None for p in compare_scenarios(Decimal(0),12,date(2024,1,31))))


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test database required')
class SimulationMySQLTests(unittest.TestCase):
    setUpClass=classmethod(active_fixtures.ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=active_fixtures.ActiveKPIMySQLTests.portfolio
    user=auth_fixtures.AuthMySQLTests.user

    def setUp(self):
        self.stored=self.portfolio();self.executive,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self,**args):
        from src.database.simulation import get_simulation_context
        return get_simulation_context(connection_factory=self.factory,**args)

    def app(self,user=None):
        from src.auth.service import read_principal
        from src.auth.session import establish_session,SESSION_KEY
        state={};establish_session(state,read_principal(user or self.executive,connection_factory=self.factory))
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25)
        app.session_state[SESSION_KEY]=state[SESSION_KEY];return app.run()

    def test_published_contract_selection_search_zero_and_stale(self):
        from src.services.simulation import simulate_principal
        r=self.read();code=r['choices'][0]['financing_code']
        selected=self.read(code=code,expected_publication_id=r['publication']['publication_id'])
        self.assertEqual(selected['contract']['financing_code'],code)
        self.assertNotIn('account_number',selected['contract'])
        self.assertEqual(self.read(search=code)['total_choices'],1)
        self.assertEqual(self.read(search='NOT_A_CODE')['total_choices'],0)
        self.portfolio([('L','100','0','0',0,0)])
        self.assertEqual(self.read(code=code,expected_publication_id=r['publication']['publication_id'])['status'],'stale_scope')
        self.assertEqual(self.read(code=code)['contract_status'],'stale_version')
        now=self.read();zero=self.read(code=now['choices'][0]['financing_code'])
        self.assertEqual(simulate_principal(zero['contract']['outstanding_principal'],12,date(2024,1,31))['status'],'zero_outstanding')

    def test_no_publication_does_not_choose_ready_candidate(self):
        with self.factory() as c:
            with c.cursor() as cur:cur.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        self.assertIsNone(self.read()['publication'])

    def test_snapshot_once_and_read_only(self):
        from src.database.active_portfolio import current_active_publication
        def change(cursor):
            p=current_active_publication(cursor);self.portfolio([('M','10','9','1',0,0)]);return p
        with patch('src.database.monitoring.current_active_publication',side_effect=change) as pointer:r=self.read()
        self.assertEqual(pointer.call_count,1)
        self.assertEqual(r['publication']['dataset_version_id'],self.stored['dataset'])
        self.assertEqual(len(r['choices']),4)

    def test_ui_calculate_sync_reset_and_access(self):
        app=self.app();app.switch_page('pages/executive/simulation.py').run();self.assertFalse(app.exception)
        app.switch_page('pages/executive/monitoring.py').run()
        code=self.read()['choices'][0]['financing_code']
        app.session_state['monitor_detail']=code;app.session_state['monitor_sim_expander']=True;app.run()
        app.button(key='monitor_sim_calculate').click().run();self.assertTrue(app.warning)
        app.selectbox(key='monitor_sim_unit').select('monthly').run()
        app.date_input(key='monitor_sim_start').set_value(date(2024,1,31)).run()
        app.number_input(key='monitor_sim_months').set_value(3).run()
        app.button(key='monitor_sim_calculate').click().run();self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_sim_result']['result']['months'],3)
        app.number_input(key='monitor_sim_months').set_value(6).run()
        self.assertIsNone(app.session_state['monitor_sim_result'])
        app.button(key='monitor_sim_reset').click().run()
        self.assertIsNone(app.session_state['monitor_sim_start']);self.assertIsNone(app.session_state['monitor_sim_result'])
        self.assertEqual(app.session_state['monitor_sim_months'],12)
        admin=self.app(self.actor)
        # Denied roles register a guarded callable URL rather than this script.
        with self.assertRaises(ValueError):admin.switch_page('pages/executive/simulation.py')
        direct=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'pages/executive/simulation.py')).run();self.assertTrue(direct.warning)

    def test_old_result_invalidates_date_contract_and_publication(self):
        app=self.app();app.switch_page('pages/executive/simulation.py').run()
        app.switch_page('pages/executive/monitoring.py').run()
        choices=self.read()['choices'];app.session_state['monitor_detail']=choices[0]['financing_code']
        app.session_state['monitor_sim_expander']=True;app.run()
        app.selectbox(key='monitor_sim_unit').select('monthly').run()
        app.date_input(key='monitor_sim_start').set_value(date(2024,1,31)).run()
        app.button(key='monitor_sim_calculate').click().run()
        self.assertIsNotNone(app.session_state['monitor_sim_result'])
        app.date_input(key='monitor_sim_start').set_value(date(2024,2,29)).run()
        self.assertIsNone(app.session_state['monitor_sim_result'])
        app.button(key='monitor_sim_calculate').click().run()
        app.session_state['monitor_detail']=choices[1]['financing_code'];app.run()
        self.assertIsNone(app.session_state['monitor_sim_result'])
        app.selectbox(key='monitor_sim_unit').select('monthly').run()
        app.date_input(key='monitor_sim_start').set_value(date(2024,1,31)).run()
        app.button(key='monitor_sim_calculate').click().run()
        self.assertIsNotNone(app.session_state['monitor_sim_result'])
        self.portfolio([('L','1','1','0',0,0)])
        # Fragment action must re-read the pointer before showing any result.
        app.button(key='monitor_sim_calculate').click().run()
        self.assertIsNone(app.session_state['monitor_sim_result'])
        self.assertTrue(any('Versi publikasi' in x.value for x in app.info))

    def test_database_transaction_rejects_writes(self):
        import pymysql
        def attempt(cursor,*args,**kwargs):cursor.execute("INSERT INTO app_users(username,display_name) VALUES('blocked_simulation','Synthetic')")
        with patch('src.database.monitoring._dashboard_context',side_effect=attempt):
            with self.assertRaises(pymysql.MySQLError) as error:self.read()
        self.assertEqual(error.exception.args[0],1792)

    def test_monitoring_state_survives_simulation_and_return(self):
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        code=self.read()['choices'][0]['financing_code']
        next(t for t in app.text_input if t.key=='monitor_search').set_value(code).run()
        app.session_state['monitor_detail']=code
        app.session_state['monitor_sort']='maturity_desc';app.session_state['monitor_page_size']=5
        app.session_state['monitor_sim_expander']=True;app.run()
        app.selectbox(key='monitor_sim_unit').select('monthly').run()
        next(b for b in app.button if b.label=='Kembali ke daftar').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_search'],code)
        self.assertIsNone(app.session_state['monitor_detail'])
        self.assertEqual(app.session_state['monitor_sort'],'maturity_desc')
        self.assertEqual(app.session_state['monitor_page_size'],5)
