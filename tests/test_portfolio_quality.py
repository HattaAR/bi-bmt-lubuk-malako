"""Quality page uses the real KPI service; writes are confined to a new test DB."""
from decimal import Decimal
import json
import os
from pathlib import Path
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

import pymysql
from streamlit.testing.v1 import AppTest
from src.auth.service import read_principal
from src.auth.session import establish_session, SESSION_KEY
from src.database.active_kpis import get_active_kpis
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests

ROOT = Path(__file__).resolve().parents[1]


class DetailRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.code = {}, None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'tr' and attrs.get('class') == 'qp-detail-row':
            self.code = attrs['data-category']
            self.rows[self.code] = ''

    def handle_data(self, data):
        if self.code:
            self.rows[self.code] += data

    def handle_endtag(self, tag):
        if tag == 'tr':
            self.code = None


class QualitySummaryTests(unittest.TestCase):
    def test_ties_zero_and_unknown_remain_explicit(self):
        from src.database.active_kpis import _summarize
        from src.database.portfolio_quality import quality_summary
        groups = [{'category':code, 'contracts':1, 'original_principal':Decimal('100'),
                   'outstanding_principal':Decimal('20'), 'overdue_principal':Decimal('1'),
                   'contracts_with_arrears':1} for code in ('KL','D','UNKNOWN')]
        snapshot = _summarize({'position_date':None}, {}, groups)
        summary = quality_summary(snapshot)
        self.assertEqual(summary['leading_codes'], ['KL','D'])
        self.assertEqual(summary['leading_outstanding'], Decimal('20'))
        self.assertTrue(summary['partial'])
        self.assertIsNone(snapshot['kpis']['npf_percent'])
        empty = quality_summary(_summarize({'position_date':None}, {}, []))
        self.assertFalse(empty['leading_codes'])
        self.assertIsNone(empty['npf_shares']['outstanding_share_percent'])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS') == '1', 'Dedicated test DB required')
class PortfolioQualityTests(unittest.TestCase):
    setUpClass = classmethod(ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio = ActiveKPIMySQLTests.portfolio
    user = AuthMySQLTests.user

    def setUp(self):
        self.stored = self.portfolio()
        self.user_id, _, _ = self.user(('executive',))
        for target in ('src.auth.service.get_connection', 'src.auth.actions.get_connection'):
            p = patch(target, self.factory)
            p.start()
            self.addCleanup(p.stop)

    def app(self, user_id=None):
        # Register real pages for native page_link; no replacement UI or guard.
        source = 'import streamlit as st\nfrom pathlib import Path\np=Path('+repr(str(ROOT))+')\nst.navigation([st.Page(p/"pages/executive/quality.py",default=True),st.Page(p/"pages/executive/monitoring.py")],position="hidden").run()'
        app = AppTest.from_string(source, default_timeout=20)
        if user_id is not False:
            state = {}
            establish_session(state, read_principal(user_id or self.user_id, connection_factory=self.factory))
            app.session_state[SESSION_KEY] = state[SESSION_KEY]
        return app.run()

    def assert_scope(self, app, **filters):
        from src.ui.shared.formatters import rupiah, percent
        self.assertFalse(app.exception)
        expected = get_active_kpis(include_context=True, connection_factory=self.factory, **filters)
        html = '\n'.join(x.value for x in app.get('html'))
        self.assertIn('Tanggal posisi belum dikonfirmasi', html)
        self.assertNotIn('Data ilustrasi', html)
        self.assertIn(percent(expected['kpis']['npf_percent']), html)
        parsed = DetailRows()
        parsed.feed(html)
        for row in expected['composition']:
            if row['code'] != 'UNKNOWN' or row['contracts']:
                self.assertIn(rupiah(row['overdue_principal']), html)
                self.assertIn(rupiah(row['outstanding_principal']), html)
                self.assertIn(rupiah(row['overdue_principal']), parsed.rows[row['code']])
                self.assertIn(rupiah(row['outstanding_principal']), parsed.rows[row['code']])
                self.assertIn(str(row['contracts']), parsed.rows[row['code']])
        self.assertIn('qp-donut', html)
        return expected

    def test_aggregate_reconciles_category_arrears(self):
        result = get_active_kpis(connection_factory=self.factory)
        self.assertEqual([r['overdue_principal'] for r in result['composition']],
                         [Decimal('0'), Decimal('7'), Decimal('0'), Decimal('8'), Decimal('0')])
        self.assertEqual(sum(r['overdue_principal'] for r in result['composition']), result['kpis']['overdue_principal'])
        self.assertEqual(result['kpis']['contracts_with_arrears'], 2)
        self.assertEqual(result['npf_contracts'], 3)

    def test_metric_stays_selected_without_default_state_warning(self):
        with patch('streamlit.elements.lib.policies._shown_default_value_warning',False), patch('streamlit.elements.lib.policies._LOGGER.warning') as warning:
            app=self.app()
            self.assertEqual(app.button_group(key='quality_composition_basis').value,'Outstanding')
            for value in ('Jumlah Kontrak',None,'Outstanding',None):
                app.button_group(key='quality_composition_basis').set_value(value).run()
                self.assertFalse(app.exception)
                self.assertIsNotNone(app.button_group(key='quality_composition_basis').value)
                self.assert_scope(app)
            warning.assert_not_called()

    def test_filters_and_reset_keep_entire_scope(self):
        app = self.app()
        self.assert_scope(app)
        m, s = self.stored['marketing'][0], self.stored['sectors'][1]
        app.selectbox[0].select(m).run()
        self.assert_scope(app, marketing_id=m)
        app.selectbox[1].select(s).run()
        self.assert_scope(app, marketing_id=m, sector_id=s)
        app.selectbox[0].select(None).run()
        self.assert_scope(app, sector_id=s)
        next(b for b in app.button if b.label == 'Reset filter').click().run()
        self.assert_scope(app)

    def test_empty_zero_and_unknown(self):
        for rows, reason in (([], 'empty_selection'), ([('KL','100','0','1',0,0)], 'zero_outstanding'),
                             ([('OTHER','100','50','2',0,0)], 'unknown_collectibility')):
            self.portfolio(rows)
            app = self.app()
            result = self.assert_scope(app)
            self.assertEqual(result['npf_reason'], reason)
            self.assertTrue(app.info)

    def test_no_publication_and_database_failure(self):
        with self.factory() as conn:
            with conn.cursor() as c:
                c.execute('DELETE FROM current_publications WHERE dataset_kind=%s', ('active',))
            conn.commit()
        app = self.app()
        self.assertFalse(app.exception)
        self.assertTrue(app.info)
        with patch('src.auth.actions.get_connection', side_effect=pymysql.OperationalError(2003,'PRIVATE_DRIVER')):
            app = self.app()
        self.assertFalse(app.exception)
        self.assertNotIn('PRIVATE_DRIVER', app.error[0].value)

    def test_direct_access_guards_and_revocation(self):
        self.assertTrue(self.app(False).warning)
        admin, _, _ = self.user(('admin',))
        denied = self.app(admin)
        self.assertTrue(denied.error)
        self.assertFalse(any('qp-donut' in x.value for x in denied.get('html')))
        app = self.app()
        self.assert_scope(app)
        with self.factory() as conn:
            with conn.cursor() as c:
                c.execute('DELETE FROM app_user_roles WHERE user_id=%s', (self.user_id,))
            conn.commit()
        app.run()
        self.assertTrue(app.error or app.warning)

    def test_page_reads_snapshot_once(self):
        from src.database.active_portfolio import current_active_publication
        def switch(cursor):
            first = current_active_publication(cursor)
            self.portfolio([('M','100','9','2',0,0)])
            return first
        with patch('src.database.active_kpis.current_active_publication', side_effect=switch) as pointer:
            app = self.app()
        self.assertFalse(app.exception)
        self.assertEqual(pointer.call_count, 1)
        html = '\n'.join(x.value for x in app.get('html'))
        self.assertIn('Rp200,00', html)
        self.assertIn('Rp15,00', html)

    def test_real_navigation_executive_only_and_round_trip(self):
        anonymous = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
        with self.assertRaises(ValueError):
            anonymous.switch_page('pages/executive/quality.py')
        admin, _, _ = self.user(('admin',))
        for user_id in (admin, self.user_id):
            app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20)
            state = {}
            establish_session(state, read_principal(user_id, connection_factory=self.factory))
            app.session_state[SESSION_KEY] = state[SESSION_KEY]
            app.run()
            if user_id == admin:
                with self.assertRaises(ValueError):
                    app.switch_page('pages/executive/quality.py')
            else:
                app.switch_page('pages/executive/quality.py').run()
                self.assert_scope(app)
                app.switch_page('pages/executive/home.py').run()
                self.assertFalse(app.exception)
                self.assertTrue(any('<h1>Beranda</h1>' in x.value for x in app.get('html')))

    def test_visual_setup(self):
        self.portfolio([('L','4000000000','3214567890','0',0,0),
                        ('KL','2000000000','1812345678','7000000',0,1),
                        ('D','1000000000','720000000','0',1,0),
                        ('M','900000000','550000000','8000000',1,1)])
        (ROOT/'tests/executive_visual_config.json').write_text(json.dumps({'database':self.db_name,'user_id':self.user_id}))
