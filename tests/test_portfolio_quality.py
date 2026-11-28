"""Retired Quality URL remains guarded and opens the published summary.

Donut/metric-switch page contracts were superseded on 13 November 2026;
service category-arrears invariants remain relevant.
"""
from decimal import Decimal
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from src.auth.service import read_principal
from src.auth.session import establish_session,SESSION_KEY
from src.database.active_kpis import get_active_kpis
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests

ROOT=Path(__file__).resolve().parents[1]


class QualitySummaryTests(unittest.TestCase):
    def test_ties_zero_and_unknown_remain_explicit(self):
        from src.database.active_kpis import _summarize
        from src.database.portfolio_quality import quality_summary
        groups=[dict(category=code,contracts=1,original_principal=Decimal('100'),
            outstanding_principal=Decimal('20'),overdue_principal=Decimal('1'),contracts_with_arrears=1)
            for code in ('KL','D','UNKNOWN')]
        snapshot=_summarize({'position_date':None},{},groups)
        summary=quality_summary(snapshot)
        self.assertEqual(summary['leading_codes'],['KL','D'])
        self.assertEqual(summary['leading_outstanding'],Decimal('20'))
        self.assertTrue(summary['partial']);self.assertIsNone(snapshot['kpis']['npf_percent'])
        empty=quality_summary(_summarize({'position_date':None},{},[]))
        self.assertFalse(empty['leading_codes']);self.assertIsNone(empty['npf_shares']['outstanding_share_percent'])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Separate synthetic database required')
class PortfolioQualityTests(unittest.TestCase):
    setUpClass=classmethod(ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=ActiveKPIMySQLTests.portfolio
    user=AuthMySQLTests.user

    def setUp(self):
        self.stored=self.portfolio()
        self.user_id,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def app(self,identifier=None,path='app.py'):
        app=AppTest.from_file(str(ROOT/path),default_timeout=20)
        if identifier is not False:
            state={};establish_session(state,read_principal(identifier or self.user_id,connection_factory=self.factory))
            app.session_state[SESSION_KEY]=state[SESSION_KEY]
        return app.run()

    def assert_summary(self,app):
        self.assertFalse(app.exception)
        markup='\n'.join(x.value for x in app.get('html') if not x.value.lstrip().startswith('<style>'))
        self.assertIn('<h1>Ringkasan Portofolio</h1>',markup)
        self.assertEqual(markup.count('<table'),1)
        self.assertIn('<table class="ps-comparison"',markup)
        self.assertNotIn('qp-donut',markup)
        return markup

    def test_legacy_navigation_keeps_filters_and_has_no_separate_quality_menu(self):
        app=self.app()
        m,s=self.stored['marketing'][0],self.stored['sectors'][1]
        app.selectbox[0].select(m).run();app.selectbox[1].select(s).run()
        self.assertEqual([box.value for box in app.selectbox],[m,s])
        app.switch_page('pages/executive/quality.py').run()
        markup=self.assert_summary(app)
        self.assertEqual([box.value for box in app.selectbox],[m,s])
        expected=get_active_kpis(connection_factory=self.factory,marketing_id=m,sector_id=s)
        self.assertIn('data-value="'+str(expected['kpis']['outstanding_principal'])+'"',markup)
        self.assertFalse(any('Kualitas Portofolio'==link.label for link in app.get('page_link')))

    def test_direct_alias_guard_blocks_anonymous_and_admin(self):
        self.assertTrue(self.app(False,path='pages/executive/quality.py').warning)
        admin,_,_=self.user(('admin',))
        app=self.app(admin,path='pages/executive/quality.py')
        self.assertTrue(app.error);self.assertFalse(any('ps-kpis' in el.value for el in app.get('html')))

    def test_alias_rechecks_revoked_role(self):
        app=self.app();self.assert_summary(app)
        with self.factory() as c:
            with c.cursor() as q:q.execute('DELETE FROM app_user_roles WHERE user_id=%s',(self.user_id,))
            c.commit()
        app.switch_page('pages/executive/quality.py').run()
        self.assertFalse(app.exception)
        self.assertFalse(any('class="ps-kpis"' in el.value for el in app.get('html')))

    def test_alias_without_publication_does_not_fabricate_zero(self):
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        app=self.app();app.switch_page('pages/executive/quality.py').run()
        self.assertFalse(app.exception);self.assertTrue(app.info)
        markup='\n'.join(el.value for el in app.get('html') if not el.value.lstrip().startswith('<style>'))
        self.assertIn('<h1>Ringkasan Portofolio</h1>',markup)
        self.assertNotIn('data-bmt-count="0',markup)

    def test_aggregate_reconciles_category_arrears(self):
        result=get_active_kpis(connection_factory=self.factory)
        self.assertEqual([r['overdue_principal'] for r in result['composition']],
            [Decimal('0'),Decimal('7'),Decimal('0'),Decimal('8'),Decimal('0')])
        self.assertEqual(sum(r['overdue_principal'] for r in result['composition']),result['kpis']['overdue_principal'])
        self.assertEqual(result['kpis']['contracts_with_arrears'],2)
        self.assertEqual(result['npf_contracts'],3)


if __name__=='__main__':unittest.main()
