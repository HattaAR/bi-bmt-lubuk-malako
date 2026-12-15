"""Beranda integration tests; all fixtures and authentication use a dedicated DB."""
from decimal import Decimal
from pathlib import Path
import json
import os
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from src.auth.service import read_principal
from src.auth.session import establish_session, SESSION_KEY
from src.database.active_kpis import get_active_kpis
from src.database.active_portfolio import current_active_publication
from src.ui.executive.layout import CATEGORIES
from src.ui.shared.formatters import rupiah
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests

ROOT = Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS') == '1', 'Dedicated test DB required')
class ExecutiveHomeTests(unittest.TestCase):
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

    def app(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20)
        state = {}
        establish_session(state, read_principal(self.user_id, connection_factory=self.factory))
        app.session_state[SESSION_KEY] = state[SESSION_KEY]
        return app.run()

    def assert_data(self, app, **filters):
        self.assertFalse(app.exception)
        expected = get_active_kpis(connection_factory=self.factory, include_context=True, **filters)
        html = '\n'.join(item.value for item in app.get('html') if not item.value.lstrip().startswith('<style>'))
        self.assertFalse(app.expander)
        self.assertNotIn('Catatan Interpretasi', html)
        self.assertNotIn('Catatan Kebijakan', html)
        self.assertNotIn('bmt-table-footer', html)
        self.assertEqual(html.count('<table'), 1)
        self.assertIn('<table class="ps-comparison"', html)
        for row in expected['composition']:
            if row['code']=='UNKNOWN' and row['contracts']==0:continue
            self.assertIn(CATEGORIES[row['code']][0],html)
            self.assertIn('data-value="'+str(row['outstanding_principal'])+'"',html)
        self.assertIn(rupiah(expected['kpis']['outstanding_principal']), html)
        text=' '.join(item.value for item in app.markdown)
        lancar=next(row for row in expected['composition'] if row['code']=='L')
        self.assertIn('**'+str(lancar['contracts_with_arrears'])+'** kontrak Lancar yang menunggak',text)
        self.assertIn('**'+str(expected['npf_contracts'])+'** kontrak KL/D/M',text)
        self.assertIn('Tanggal posisi belum dikonfirmasi', html)
        self.assertIn('**'+str(expected['context']['review']['total'])+'** kontrak unik Perlu Ditinjau',text)
        for row in expected['context']['review']['rows']:self.assertNotIn(row['financing_code'],html)
        return expected

    def test_filters_combination_and_reset(self):
        app = self.app()
        self.assert_data(app)
        m, s = self.stored['marketing'][0], self.stored['sectors'][1]
        app.selectbox[0].select(m).run()
        self.assert_data(app, marketing_id=m)
        app.selectbox[1].select(s).run()
        self.assert_data(app, marketing_id=m, sector_id=s)
        app.selectbox[0].select(None).run()
        self.assert_data(app, sector_id=s)
        next(b for b in app.button if b.label == 'Reset filter').click().run()
        self.assert_data(app)
        self.assertEqual([i.value for i in app.selectbox], [None, None])

    def test_empty_zero_and_unknown(self):
        for rows, reason in (([], 'empty_selection'), ([('KL','100','0','1',0,0)], 'zero_outstanding'), ([('OTHER','100','50','0',0,0)], 'unknown_collectibility')):
            self.portfolio(rows)
            app = self.app()
            result = self.assert_data(app)
            self.assertEqual(result['npf_reason'], reason)
            self.assertTrue(app.info)
            rendered = '\n'.join(el.value for el in app.get('html') if not el.value.lstrip().startswith('<style>'))
            self.assertEqual(rendered.count('class="bmt-kpi ps-kpi"'), 3)
            self.assertIn('<strong>T/A</strong><span>NPF (KL/D/M)</span>', rendered)
            self.assertIn('Acuan pemantauan NPF 5%', rendered)
            self.assertIn('Status batas belum tersedia untuk cakupan ini', rendered)
            self.assertNotIn('ps-ring-badge', rendered)
            self.assertNotIn('Aman (≤ 5%)', rendered)
            self.assertNotIn('Waspada (&gt; 5%)', rendered)

    def test_sidebar_visits_preserve_only_each_pages_filters(self):
        app = self.app()
        marketing, sector = self.stored['marketing'][0], self.stored['sectors'][1]

        def dimension(label):
            return next(widget for widget in app.selectbox if widget.label == label)

        dimension('Marketing').select(marketing).run()
        app.switch_page('pages/executive/concentration.py').run()
        self.assertIsNone(dimension('Marketing').value)
        dimension('Sektor').select(sector).run()
        app.switch_page('pages/executive/marketing.py').run()
        self.assertIsNone(dimension('Marketing').value)
        self.assertIsNone(dimension('Sektor').value)
        app.switch_page('pages/executive/concentration.py').run()
        self.assertEqual(dimension('Sektor').value, sector)
        next(button for button in app.button if button.label == 'Reset filter').click().run()
        self.assertIsNone(dimension('Sektor').value)
        app.switch_page('pages/executive/home.py').run()
        self.assertEqual(dimension('Marketing').value, marketing)
        self.assertIsNone(dimension('Sektor').value)
        self.assert_data(app, marketing_id=marketing)

    def test_no_publication_and_failure_are_safe(self):
        with self.factory() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM current_publications WHERE dataset_kind=%s', ('active',))
            conn.commit()
        app = self.app()
        self.assertFalse(app.exception)
        self.assertTrue(app.info)
        self.assertFalse(app.dataframe)
        with patch('src.auth.actions.get_connection', side_effect=pymysql.OperationalError(2003,'SECRET_DRIVER')):
            app = self.app()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn('SECRET_DRIVER', app.error[0].value)

    def test_context_pinned_when_publication_changes(self):
        first = self.stored
        with patch('src.database.active_kpis.current_active_publication', side_effect=lambda cursor: self.switch_after_read(cursor)) as reader:
            result = get_active_kpis(include_context=True, connection_factory=self.factory)
        self.assertEqual(reader.call_count, 1)
        self.assertEqual(result['publication']['dataset_version_id'], first['dataset'])
        self.assertEqual([r['id'] for r in result['context']['marketing']], first['marketing'])
        self.assertEqual(result['npf_contracts'], 3)
        self.assertEqual(result['context']['review']['total'], 3)
        self.assertTrue(all(r['financing_code'].startswith(f'PB-{first["dataset"]:06d}-') for r in result['context']['review']['rows']))
        self.assertEqual(result['kpis']['outstanding_principal'], Decimal('200'))

    def switch_after_read(self, cursor):
        pinned = current_active_publication(cursor)
        self.portfolio([('M','100','90','5',0,0)])
        return pinned

    def test_visual_fixture_setup(self):
        self.portfolio([('L','4000000000','3214567890','0',0,0),
                        ('KL','2000000000','1812345678','7000000',0,1),
                        ('D','1000000000','720000000','0',1,0),
                        ('M','900000000','550000000','8000000',1,1)])
        # Only synthetic IDs; the separate browser entrypoint cannot connect to bi_bmt.
        config = {'database': self.db_name, 'user_id': self.user_id}
        (ROOT / 'tests/executive_visual_config.json').write_text(json.dumps(config), encoding='utf-8')

    def test_review_rule_order_limit_and_privacy(self):
        self.portfolio([('L','100','90','0',0,0), ('L','100','80','10',0,1),
                        ('KL','100','70','0',1,0), ('M','100','60','30',1,1),
                        ('D','100','50','10',0,0), ('M','100','40','20',1,0)])
        result = get_active_kpis(include_context=True, connection_factory=self.factory)
        review = result['context']['review']
        self.assertEqual(review['total'], 5)
        self.assertEqual([r['overdue_principal'] for r in review['rows']], [Decimal('30'), Decimal('20'), Decimal('10'), Decimal('10')])
        self.assertEqual(len({r['financing_code'] for r in review['rows']}), 4)
        self.assertTrue(all('account_number' not in r and 'recorded_account_number' not in r for r in review['rows']))

    def test_paired_composition_keeps_kpis_and_review_scope(self):
        app = self.app()
        before = self.assert_data(app)
        self.assertFalse(app.segmented_control)
        self.assertEqual('\n'.join(h.value for h in app.get('html')).count('<table class="ps-comparison"'), 1)
        self.assert_data(app)
        after = get_active_kpis(connection_factory=self.factory, include_context=True)
        self.assertEqual(before['context']['review'], after['context']['review'])

    def test_sidebar_search_disabled_pages_and_logout(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20)
        state = {}
        establish_session(state, read_principal(self.user_id, connection_factory=self.factory))
        app.session_state[SESSION_KEY] = state[SESSION_KEY]
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(sum(b.disabled for b in app.button), 0)  # All executive pages are registered.
        self.assertTrue(any(link.label=='Panduan Membaca Dashboard' for link in app.get('page_link')))
        app.text_input[0].set_value('Evaluasi').run()
        self.assertFalse(app.exception)
        self.assertTrue(any(link.label=='Evaluasi Pembiayaan Selesai' for link in app.get('page_link')))
        self.assertFalse(any(b.label == 'Riwayat & Tren' for b in app.button))
        next(b for b in app.button if b.label == 'Keluar').click().run()
        self.assertFalse(app.exception)
        self.assertNotIn(SESSION_KEY, app.session_state)
        self.assertEqual(app.title[0].value, 'Masuk ke BI BMT')

if __name__ == '__main__':
    unittest.main()
