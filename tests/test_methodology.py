"""No trained-model claims without evidence; real app navigation in a test DB."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests import test_history_trends as fixtures


class MethodologyEvidenceTests(unittest.TestCase):
    def test_missing_results_are_unknown_not_zero_or_a_winner(self):
        from src.services.methodology import inspect_evidence,evaluation_rows,ALGORITHMS,EVALUATIONS
        with tempfile.TemporaryDirectory() as folder:
            evidence=inspect_evidence(Path(folder))
        self.assertEqual(evidence['status'],'not_found')
        self.assertIsNone(evidence['selected_model']);self.assertFalse(evidence['scoring_enabled'])
        for mode in EVALUATIONS:
            rows=evaluation_rows(evidence,mode)
            self.assertEqual([r['algorithm'] for r in rows],list(ALGORITHMS))
            self.assertTrue(all(v is None for r in rows for k,v in r.items() if k!='algorithm'))

    def test_unreviewed_files_never_activate_or_deserialize_a_model(self):
        from src.services.methodology import inspect_evidence
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'models').mkdir();(root/'notebooks').mkdir()
            (root/'models'/'unreviewed.pkl').write_bytes(b'untrusted synthetic artifact')
            (root/'notebooks'/'experiment.ipynb').write_text('{"cells":[],"metadata":{"winner":"invented"}}')
            with patch('pickle.load',side_effect=AssertionError('Must not deserialize')):
                result=inspect_evidence(root)
        self.assertEqual(result['status'],'unverified');self.assertEqual(len(result['files']),2)
        self.assertIsNone(result['selected_model']);self.assertIsNone(result['features'])
        self.assertFalse(result['scoring_enabled'])

    def test_search_is_case_insensitive_and_does_not_mutate_definitions(self):
        from src.services.methodology import filter_definitions,DEFINITIONS
        original=tuple(DEFINITIONS)
        self.assertEqual(len(filter_definitions('TINGKAT KETERLAMBATAN HISTORIS')),1)
        self.assertEqual(filter_definitions('<script>no match</script>'),[])
        self.assertEqual(tuple(DEFINITIONS),original)
        self.assertEqual(len(filter_definitions('  ')),len(DEFINITIONS))


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB only')
class MethodologyMySQLTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.HistoryTrendsMySQLTests.setUpClass.__func__)
    setUp=fixtures.HistoryTrendsMySQLTests.setUp
    portfolio=fixtures.HistoryTrendsMySQLTests.portfolio
    user=fixtures.HistoryTrendsMySQLTests.user
    app=fixtures.HistoryTrendsMySQLTests.app

    def page(self):
        app=self.app();return app.switch_page('pages/executive/methodology.py').run()

    def test_tabs_unavailable_evaluation_and_definition_search(self):
        from src.ui.executive.methodology import TABS
        app=self.page();self.assertFalse(app.exception)
        self.assertTrue(app.get('download_button'))
        self.assertEqual([t.label for t in app.tabs],list(TABS))
        for tab in TABS:
            app.session_state['methodology_tabs']=tab;app.run();self.assertFalse(app.exception)
        search=next(t for t in app.text_input if t.label=='Cari indikator')
        search.set_value('TINGKAT KETERLAMBATAN HISTORIS').run();self.assertFalse(app.exception)
        search=next(t for t in app.text_input if t.label=='Cari indikator')
        search.set_value('<script>no match</script>').run();self.assertFalse(app.exception)
        self.assertTrue(any('Tidak ada indikator' in x.value for x in app.info))

    def test_guard_direct_admin_and_revoked_role(self):
        with self.assertRaises(ValueError):self.app(self.actor).switch_page('pages/executive/methodology.py')
        direct=AppTest.from_file(str(Path('pages/executive/methodology.py').resolve())).run()
        self.assertTrue(direct.warning)
        app=self.page()
        with self.factory() as c:
            with c.cursor() as cur:cur.execute('DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s',(self.executive,'executive'))
            c.commit()
        app.run();self.assertFalse(app.exception);self.assertEqual(app.title[0].value,'Masuk ke BI BMT')

    def test_missing_publication_and_safe_database_failure(self):
        from src.database.history_trends import assess_readiness
        result=dict(current=None,reports=[],inventory=[],readiness=assess_readiness([]))
        with patch('src.database.history_trends.get_history_trends',return_value=result):
            app=self.page();self.assertFalse(app.exception)
            from src.ui.executive.methodology import TABS
            app.session_state['methodology_tabs']=TABS[2];app.run();self.assertFalse(app.exception)
            html=' '.join(x.proto.body for x in app.get('html'))
            self.assertIn('Belum ada publikasi aktif',html)
            self.assertIn('Belum tercatat',html)
        with patch('src.database.history_trends.get_history_trends',side_effect=pymysql.OperationalError(2003,'PRIVATE_CONNECTION')):
            app=self.page()
        self.assertFalse(app.exception);self.assertTrue(app.error)
        self.assertNotIn('PRIVATE_CONNECTION',app.error[0].value)
