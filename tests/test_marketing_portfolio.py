"""Marketing portfolio tests; writes only to fresh opt-in MySQL test databases."""
from decimal import Decimal,localcontext
from pathlib import Path
import os
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests
from src.auth.service import read_principal
from src.auth.session import establish_session,SESSION_KEY

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB required')
class MarketingPortfolioTests(unittest.TestCase):
    setUpClass=classmethod(ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=ActiveKPIMySQLTests.portfolio
    user=AuthMySQLTests.user

    def setUp(self):
        self.stored=self.portfolio()
        self.actor,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self,**filters):
        from src.auth.actions import read_marketing_portfolio
        principal=read_principal(self.actor,connection_factory=self.factory)
        state={};establish_session(state,principal)
        return read_marketing_portfolio(state,**filters)

    def app(self,user=None):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=25)
        if user is not False:
            state={};establish_session(state,read_principal(user or self.actor,connection_factory=self.factory))
            app.session_state[SESSION_KEY]=state[SESSION_KEY]
        return app.run()

    def test_group_denominators_totals_and_arrears(self):
        r=self.read();a,b={g['id']:g for g in r['groups']}.values()
        with localcontext() as c:
            c.prec=50
            byid={g['id']:g['kpis'] for g in r['groups']}
            a,b=[byid[i] for i in self.stored['marketing']]
            self.assertEqual(a['npf_percent'],Decimal(30)/130*100)
            self.assertEqual(b['npf_percent'],Decimal(70)/70*100)
        self.assertEqual(r['totals']['npf_percent'],Decimal(50))
        self.assertNotEqual(r['totals']['npf_percent'],(a['npf_percent']+b['npf_percent'])/2)
        self.assertEqual(a['contracts_with_arrears'],1)
        self.assertEqual(b['contracts_with_arrears'],1)
        for key in ('active_contracts','outstanding_principal','overdue_principal','contracts_with_arrears','npf_outstanding'):
            self.assertEqual(sum(g['kpis'][key] for g in r['groups']),r['totals'][key])
        self.assertEqual(len(r['groups']),2) # Same labels, distinct IDs.

    def test_filters_and_drilldown_same_scope(self):
        from src.database.monitoring import get_monitoring
        m,s=self.stored['marketing'][0],self.stored['sectors'][1]
        for f,count in (({'marketing_id':m},2),({'sector_id':s},2),({'marketing_id':m,'sector_id':s},1)):
            r=self.read(**f);self.assertEqual(r['totals']['active_contracts'],count)
            for g in r['groups']:
                detail=get_monitoring(connection_factory=self.factory,marketing_id=g['id'],sector_id=f.get('sector_id'),scope='all',expected_publication_id=r['publication']['publication_id'])
                self.assertEqual(detail['summary']['contracts'],g['kpis']['active_contracts'])
                self.assertEqual(detail['summary']['outstanding_principal'],g['kpis']['outstanding_principal'])

    def test_empty_zero_unknown_and_safe_markup(self):
        from src.ui.executive.marketing import quality_card_html
        from src.database.marketing_analysis import get_marketing_analysis
        r=self.read(marketing_id=18446744073709551615)
        self.assertEqual(r['status'],'empty_selection')
        self.assertFalse(get_marketing_analysis(marketing_id=18446744073709551615,connection_factory=self.factory)['groups'])
        self.portfolio([('L','1','0','0',0,0),('OTHER','1','100','2',1,1)])
        r=self.read();self.assertIsNone(r['totals']['npf_percent'])
        self.assertTrue(any(g['npf_reason']=='zero_outstanding' for g in r['groups']))
        current=get_marketing_analysis(connection_factory=self.factory)
        html=''.join(quality_card_html(g) for g in current['groups'])
        self.assertIn('Sisa pokok nol',html)
        self.assertIn('Rp100,00 (100,00% sisa pokok).',html)
        self.assertNotIn('NPF Gabungan (0,00%)',html)
        current['groups'][0]['label']='<script>secret</script>'
        html=quality_card_html(current['groups'][0])
        self.assertNotIn('<script>secret',html)
        self.assertIn('&lt;script&gt;',html)

    def test_snapshot_once_and_no_publication(self):
        from src.database.active_portfolio import current_active_publication
        def change(cursor):
            p=current_active_publication(cursor);self.portfolio([('M','1','1','1',0,0)]);return p
        with patch('src.database.concentration.current_active_publication',side_effect=change) as pointer:r=self.read()
        self.assertEqual(pointer.call_count,1)
        self.assertEqual(r['totals']['outstanding_principal'],Decimal(200))
        with self.factory() as conn:
            with conn.cursor() as cur:cur.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            conn.commit()
        self.assertEqual(self.read()['status'],'no_publication')
        app=self.app();app.switch_page('pages/executive/marketing.py').run()
        self.assertFalse(app.exception);self.assertTrue(app.info)

    def test_ui_reset_access_and_safe_connection_failure(self):
        from src.ui.executive.layout import MARKETING_FILTERS, MONITOR_FILTERS

        app=self.app();app.switch_page('pages/executive/marketing.py').run()
        self.assertFalse(app.exception)
        next(x for x in app.selectbox if x.label=='Marketing').select(self.stored['marketing'][0]).run()
        next(x for x in app.selectbox if x.label=='Sektor').select(self.stored['sectors'][1]).run()
        self.assertEqual(app.session_state[MARKETING_FILTERS[0]],self.stored['marketing'][0])
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertIsNone(app.session_state[MARKETING_FILTERS[0]])
        self.assertIsNone(app.session_state[MARKETING_FILTERS[1]])
        self.assertTrue(all(key not in app.session_state for key in MONITOR_FILTERS))
        admin,_,_=self.user(('admin',))
        with self.assertRaises(ValueError):self.app(admin).switch_page('pages/executive/marketing.py')
        direct=AppTest.from_file(str(ROOT/'pages/executive/marketing.py')).run();self.assertTrue(direct.warning)
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'SECRET_CONNECTION')):
            app=self.app();app.switch_page('pages/executive/marketing.py').run()
        self.assertTrue(app.error);self.assertNotIn('SECRET_CONNECTION',app.error[0].value)
