"""Public explanations must remain separate from unverified experiment claims."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tests import test_methodology as fixtures


class MethodologyPresentationTests(unittest.TestCase):
    def test_download_is_for_leaders_without_internal_paths_or_artifact_names(self):
        from src.services.methodology import public_documentation
        text=public_documentation()
        for required in ('NPF','KL+D+M','Simulasi','tanggal posisi','pokok','belum'):
            self.assertIn(required,text)
        for forbidden in ('D:/','C:/','src/','docs/','.env','joblib.load','password'):
            self.assertNotIn(forbidden,text)

    def test_evidence_status_does_not_expose_candidate_paths_or_invent_results(self):
        from src.ui.executive.methodology import metadata_html,metrics_html
        from src.services.methodology import inspect_evidence
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'models').mkdir();(root/'models/private_unverified.pkl').write_bytes(b'not a model')
            evidence=inspect_evidence(root)
        html=metadata_html(evidence)
        self.assertIn('belum diverifikasi',html);self.assertNotIn('private_unverified',html)
        self.assertNotIn('models/',html)
        self.assertEqual(metrics_html(evidence,'Data Uji').count('Hasil belum terverifikasi'),25)


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB only')
class MethodologyLazyTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.MethodologyMySQLTests.setUpClass.__func__)
    setUp=fixtures.MethodologyMySQLTests.setUp
    portfolio=fixtures.MethodologyMySQLTests.portfolio
    user=fixtures.MethodologyMySQLTests.user
    app=fixtures.MethodologyMySQLTests.app
    page=fixtures.MethodologyMySQLTests.page

    def test_lazy_config_and_features_closed_and_open(self):
        from src.ui.executive.methodology import TABS,configuration_html,feature_html
        with patch('src.ui.executive.methodology.configuration_html',wraps=configuration_html) as configuration,patch('src.ui.executive.methodology.feature_html',wraps=feature_html) as features:
            app=self.page();self.assertFalse(app.exception)
            configuration.assert_not_called();features.assert_not_called()
            app.session_state['methodology_features']=True;app.run()
            self.assertFalse(app.exception);self.assertEqual(features.call_count,1)
            app.session_state['methodology_features']=False;app.run();self.assertEqual(features.call_count,1)
            app.session_state['methodology_tabs']=TABS[1];app.run();configuration.assert_not_called()
            app.session_state['methodology_configuration']=True;app.run()
            self.assertFalse(app.exception);self.assertEqual(configuration.call_count,1)
            app.session_state['methodology_configuration']=False;app.run();self.assertEqual(configuration.call_count,1)

    def test_date_explainer_remains_available_with_shared_header(self):
        from src.ui.executive.methodology import TABS

        app = self.page()
        app.session_state['methodology_tabs'] = TABS[2]
        app.run()
        self.assertFalse(any('mm-dates' in node.value for node in app.get('html')))
        app.session_state['methodology_dates'] = True
        app.run()
        self.assertFalse(app.exception)
        html = next(node.value for node in app.get('html') if 'class="mm-section mm-dates"' in node.value)
        for label in ('Tanggal posisi', 'Waktu ekspor', 'Waktu unggah', 'Waktu publikasi'):
            self.assertIn(label, html)

if __name__=='__main__':unittest.main()
