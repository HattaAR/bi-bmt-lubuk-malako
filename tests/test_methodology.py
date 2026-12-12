"""Dashboard guide, K-Means metadata, and real app navigation in a test DB."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests import test_history_trends as fixtures


class MethodologyGuideTests(unittest.TestCase):
    def test_segmentation_metadata_reflects_kmeans_and_has_no_lightgbm(self):
        from src.services.methodology import ANALYSES, DEFINITIONS, public_documentation, segmentation_metadata
        meta = segmentation_metadata()
        self.assertIn('K-Means', meta['title'])
        details_text = ' '.join(f'{k} {v}' for k, v in meta['details'])
        for expected in ('K-Means', 'MinMaxScaler', 'Tunggakan besar', 'Tunggakan kecil–menengah', 'Tunggakan sebagian'):
            self.assertIn(expected, details_text)
        combined = ' '.join(
            [meta['title'], meta['summary'], meta['limit'], details_text, public_documentation()]
            + [' '.join(row) for row in ANALYSES]
            + [' '.join(row) for row in DEFINITIONS]
        )
        for forbidden in ('LightGBM', 'LGBM', 'Skor model', 'Simulasi Cakupan', 'Penggunaan Skor'):
            self.assertNotIn(forbidden, combined)

    def test_search_is_case_insensitive_and_does_not_mutate_definitions(self):
        from src.services.methodology import filter_definitions, DEFINITIONS
        original = tuple(DEFINITIONS)
        self.assertEqual(len(filter_definitions('TINGKAT KETERLAMBATAN HISTORIS')), 1)
        self.assertEqual(len(filter_definitions('k-means')), 1)
        self.assertEqual(filter_definitions('<script>no match</script>'), [])
        self.assertEqual(tuple(DEFINITIONS), original)
        self.assertEqual(len(filter_definitions('  ')), len(DEFINITIONS))


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS') == '1', 'Dedicated test DB only')
class MethodologyMySQLTests(unittest.TestCase):
    setUpClass = classmethod(fixtures.HistoryTrendsMySQLTests.setUpClass.__func__)
    setUp = fixtures.HistoryTrendsMySQLTests.setUp
    portfolio = fixtures.HistoryTrendsMySQLTests.portfolio
    user = fixtures.HistoryTrendsMySQLTests.user
    app = fixtures.HistoryTrendsMySQLTests.app

    def page(self):
        app = self.app()
        return app.switch_page('pages/executive/methodology.py').run()

    def test_two_tabs_with_definition_search_and_no_lightgbm_sections(self):
        from src.ui.executive.methodology import TABS
        app = self.page()
        self.assertFalse(app.exception)
        self.assertTrue(app.get('download_button'))
        self.assertEqual([t.label.split(': ')[-1] for t in app.tabs], ['Panduan & Segmentasi', 'Data & Definisi'])
        guide_html = ' '.join(x.value for x in app.get('html'))
        self.assertIn('Segmentasi Profil Tunggakan (K-Means)', guide_html)
        for removed in ('LightGBM', 'Penggunaan Skor', 'Skor model', 'Evaluasi Model Historis'):
            self.assertNotIn(removed, guide_html)

        app.session_state['methodology_tabs'] = TABS[1]
        app.run()
        self.assertFalse(app.exception)
        html = ' '.join(x.value for x in app.get('html'))
        self.assertIn('Arti Indikator Dashboard', html)
        self.assertIn('Profil tunggakan (K-Means)', html)
        self.assertIn('Simulasi pokok', html)
        for label in ('Evaluasi Model Historis', 'Data yang Digunakan', 'Memahami tanggal laporan',
                      'Bagaimana data diolah?', 'Ketentuan membaca hasil', 'LightGBM'):
            self.assertNotIn(label, html)
        self.assertEqual(len(app.expander), 0)

        search = next(t for t in app.text_input if t.label == 'Cari indikator')
        search.set_value('TINGKAT KETERLAMBATAN HISTORIS').run()
        self.assertFalse(app.exception)
        html = ' '.join(x.value for x in app.get('html'))
        self.assertIn('Tingkat keterlambatan historis', html)
        self.assertNotIn('Simulasi pokok', html)

        search = next(t for t in app.text_input if t.label == 'Cari indikator')
        search.set_value('<script>no match</script>').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Tidak ada indikator' in x.value for x in app.info))

    def test_removed_tab_states_fall_back_to_guide(self):
        from src.ui.executive.methodology import TABS
        for legacy in (':material/analytics: Evaluasi Model', ':material/verified_user: Penggunaan Skor'):
            with self.subTest(legacy=legacy):
                app = self.page()
                app.session_state['methodology_tabs'] = legacy
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state['methodology_tabs'], TABS[0])
                self.assertFalse(any(x.label == 'Cari indikator' for x in app.text_input))

    def test_guard_direct_admin_and_revoked_role(self):
        with self.assertRaises(ValueError):
            self.app(self.actor).switch_page('pages/executive/methodology.py')
        direct = AppTest.from_file(str(Path('pages/executive/methodology.py').resolve())).run()
        self.assertTrue(direct.warning)
        app = self.page()
        with self.factory() as c:
            with c.cursor() as cur:
                cur.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s', (self.executive, 'executive'))
            c.commit()
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, 'Masuk ke BI BMT')

    def test_missing_publication_and_safe_database_failure(self):
        from src.database.history_trends import assess_readiness
        result = dict(current=None, reports=[], inventory=[], readiness=assess_readiness([]))
        with patch('src.database.history_trends.get_history_trends', return_value=result):
            app = self.page()
            self.assertFalse(app.exception)
            from src.ui.executive.methodology import TABS
            app.session_state['methodology_tabs'] = TABS[1]
            app.run()
            self.assertFalse(app.exception)
            html = ' '.join(x.value for x in app.get('html') if x.value.startswith(('<header', '<div class="mm-summary"')))
            self.assertIn('Belum ada publikasi aktif', html)
            self.assertIn('Belum tercatat', html)
        with patch('src.database.history_trends.get_history_trends', side_effect=pymysql.OperationalError(2003, 'PRIVATE_CONNECTION')):
            app = self.page()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn('PRIVATE_CONNECTION', app.error[0].value)
