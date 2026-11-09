"""Real-page AppTest; browser separately verifies actual CCv2 rendering."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid
import pymysql
from streamlit.testing.v1 import AppTest
from tests.mysql_support import create_test_database,get_test_connection
from tests.upload_history_fixture import populate

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB required')
class UploadHistoryUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db='bi_bmt_test_hist_ui_'+uuid.uuid4().hex[:24]
        create_test_database(cls.db)
        cls.factory=staticmethod(lambda:get_test_connection(database=cls.db))
        cls.data=populate(cls.factory)

    def setUp(self):
        for target in ('src.auth.service.get_connection','src.auth.admin_actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def app(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
        app.text_input[0].set_value(self.data['username']);app.text_input[1].set_value(self.data['password'])
        app.form_submit_button[0].click().run()
        app.switch_page('pages/admin/history.py').run()
        self.assertFalse(app.exception)
        return app

    def test_detail_not_read_until_open_and_filter_reset_pagination(self):
        with patch('src.ui.admin.history.read_admin_history_detail',side_effect=AssertionError('Not opened')) as detail:
            app=self.app();detail.assert_not_called()
            self.assertEqual(app.session_state['ah_page'],1)
            app.button(key='ah_next').click().run();self.assertEqual(app.session_state['ah_page'],2)
            app.text_input(key='ah_search').set_value('Kandidat').run()
            self.assertEqual(app.session_state['ah_page'],1)
            self.assertTrue(any('7' in e.value and 'versi' in e.value for e in app.markdown))
            app.selectbox(key='ah_kind').select('historical').run()
            self.assertFalse(app.session_state['ah_visible_ids'])
            app.button(key='ah_reset').click().run()
            self.assertEqual(app.session_state['ah_search'],'');self.assertIsNone(app.session_state['ah_kind'])
            detail.assert_not_called();self.assertFalse(app.exception)

    def test_database_error_has_no_connection_details(self):
        app=self.app()
        with patch('src.database.upload_history._current',side_effect=pymysql.OperationalError(2003,'PRIVATE_CONNECTION_DETAIL')):
            app.run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn('PRIVATE_CONNECTION_DETAIL',str([e.value for e in app.error]))
