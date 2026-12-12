"""Public dashboard guide and K-Means overview presentation contracts."""
import os
import unittest
from unittest.mock import patch
from tests import test_methodology as fixtures


class MethodologyPresentationTests(unittest.TestCase):
    def test_download_is_for_leaders_without_internal_paths_or_lightgbm_claims(self):
        from src.services.methodology import public_documentation
        text = public_documentation()
        for required in (
            'NPF', 'KL+D+M', 'Simulasi', 'tanggal posisi', 'pokok', 'belum',
            'K-Means', 'Tunggakan besar', 'Tunggakan kecil–menengah', 'Tunggakan sebagian',
            'deskriptif historis',
        ):
            self.assertIn(required, text)
        for forbidden in ('D:/', 'C:/', 'src/', 'docs/', '.env', 'joblib.load', 'password', 'LightGBM', 'Skor model'):
            self.assertNotIn(forbidden, text)

    def test_segmentation_card_and_details_reflect_active_kmeans_without_paths(self):
        from src.ui.executive.methodology import segmentation_details_html, segmentation_html
        summary_html = segmentation_html()
        detail_html = segmentation_details_html()
        self.assertIn('Segmentasi Profil Tunggakan (K-Means)', summary_html)
        self.assertIn('BI tetap fokus utama', summary_html)
        self.assertIn('MinMaxScaler', detail_html)
        self.assertIn('Tunggakan sebagian', detail_html)
        for forbidden in ('models/', 'LightGBM', 'LGBM', 'Skor model'):
            self.assertNotIn(forbidden, summary_html)
            self.assertNotIn(forbidden, detail_html)


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS') == '1', 'Dedicated test DB only')
class MethodologyLazyTests(unittest.TestCase):
    setUpClass = classmethod(fixtures.MethodologyMySQLTests.setUpClass.__func__)
    setUp = fixtures.MethodologyMySQLTests.setUp
    portfolio = fixtures.MethodologyMySQLTests.portfolio
    user = fixtures.MethodologyMySQLTests.user
    app = fixtures.MethodologyMySQLTests.app
    page = fixtures.MethodologyMySQLTests.page

    def test_lazy_segmentation_details_closed_and_open(self):
        from src.ui.executive.methodology import TABS, segmentation_details_html
        with patch('src.ui.executive.methodology.segmentation_details_html', wraps=segmentation_details_html) as details:
            app = self.page()
            self.assertFalse(app.exception)
            details.assert_not_called()
            app.session_state['methodology_segmentation_details'] = True
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(details.call_count, 1)
            app.session_state['methodology_segmentation_details'] = False
            app.run()
            self.assertEqual(details.call_count, 1)
            app.session_state['methodology_tabs'] = TABS[1]
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(details.call_count, 1)


if __name__ == '__main__':
    unittest.main()
