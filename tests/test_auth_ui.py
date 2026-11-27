from dataclasses import replace
from functools import partial
import os
from pathlib import Path
import secrets
import time
import unittest
from unittest.mock import patch
import uuid

import pymysql

from streamlit.testing.v1 import AppTest

from src.auth.service import LOGIN_FAILURE_MESSAGE, read_principal
from src.auth.session import SESSION_KEY, IDLE_TIMEOUT_SECONDS, establish_session
from tests import test_auth_mysql as auth_fixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated test DB required")
class AuthUITests(unittest.TestCase):
    user = auth_fixtures.AuthMySQLTests.user

    @classmethod
    def setUpClass(cls):
        test_database_name()
        cls.db_name = "bi_bmt_test_ui_" + uuid.uuid4().hex
        create_test_database(cls.db_name)
        cls.factory = staticmethod(partial(get_test_connection, database=cls.db_name))

    def setUp(self):
        self.connection_patch = patch("src.auth.service.get_connection", self.factory)
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)
        action_patch = patch("src.auth.actions.get_connection", self.factory)
        action_patch.start()
        self.addCleanup(action_patch.stop)

    def app(self):
        return AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()

    def login(self, app, username, password):
        app.text_input[0].set_value(username)
        app.text_input[1].set_value(password)
        app.form_submit_button[0].click().run()
        self.assertFalse(app.exception)
        # Plaintext must be gone from both public and internal widget state after rerun.
        values = list(app.session_state._state.filtered_state.values())
        runtime_state = app.session_state._state._state
        internal = list(runtime_state._old_state.values())
        internal += [widget.string_value for widget in runtime_state.get_widget_states()]
        self.assertFalse(any(isinstance(v,str) and v == password for v in values + internal))
        return app

    def titles(self, app):
        return [item.value for item in app.title]

    def test_admin_navigation_actions_and_logout(self):
        _, name, password = self.user()
        app = self.login(self.app(), name, password)
        self.assertTrue(any('Unggah &amp; Validasi Data</h1>' in item.value for item in app.get('html')))
        self.assertFalse(any("body:has(.st-key-bmt_login)" in element.value for element in app.get("html")))
        # File interaction is covered by real-browser upload checks; here the
        # replacement action must remain disabled until an upload exists.
        self.assertTrue(next(button for button in app.button if button.label == 'Baca & Periksa File').disabled)
        self.assertFalse(app.exception)
        with self.assertRaises(ValueError):
            app.switch_page("pages/executive/home.py")
        with patch("src.auth.admin_actions.get_connection", self.factory):
            app.switch_page("pages/admin/history.py").run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Riwayat Unggahan</h1>' in item.value for item in app.get('html')))
        next(button for button in app.button if button.label == "Keluar").click().run()
        self.assertFalse(app.exception)
        self.assertNotIn(SESSION_KEY, app.session_state)
        self.assertIn("Masuk ke BI BMT", self.titles(app))

    def test_executive_and_explicit_dual_role_navigation(self):
        for roles in (("executive",), ("admin", "executive")):
            _, name, password = self.user(roles)
            app = self.login(self.app(), name, password)
            if roles == ("executive",):
                self.assertTrue(any('<h1>Ringkasan Portofolio</h1>' in item.value for item in app.get('html')))
                self.assertFalse(app.exception)
                self.assertTrue(any("Belum ada publikasi" in item.value for item in app.info))
                with self.assertRaises(ValueError):
                    app.switch_page("pages/admin/history.py")
            else:
                app.switch_page("pages/executive/home.py").run()
                self.assertTrue(any('<h1>Ringkasan Portofolio</h1>' in item.value for item in app.get('html')))
            self.assertFalse(app.exception)

    def test_cross_role_relogin_leaves_previous_roles_page(self):
        _,admin,password=self.user(('admin',))
        _,executive,executive_password=self.user(('executive',))
        app=self.login(self.app(),admin,password)
        with patch('src.auth.admin_actions.get_connection',self.factory):
            app.switch_page('pages/admin/history.py').run()
        next(button for button in app.button if button.label=='Keluar').click().run()
        app=self.login(app,executive,executive_password)
        self.assertTrue(any('<h1>Ringkasan Portofolio</h1>' in item.value for item in app.get('html')))
        app.switch_page('pages/executive/quality.py').run()
        next(button for button in app.button if button.label=='Keluar').click().run()
        app=self.login(app,admin,password)
        self.assertTrue(any('Unggah &amp; Validasi Data</h1>' in item.value for item in app.get('html')))

    def test_wrong_or_inactive_login_generic_and_no_password_persistence(self):
        for active in (True, False):
            _, name, password = self.user(active=active)
            entered = secrets.token_urlsafe(32) if active else password
            app = self.login(self.app(), name, entered)
            self.assertNotIn(SESSION_KEY, app.session_state)
            self.assertEqual(app.error[0].value, LOGIN_FAILURE_MESSAGE)

    def test_expiry_revocation_and_independent_sessions(self):
        user_id, name, password = self.user(("admin", "executive"))
        app = self.login(self.app(), name, password)
        other = self.app()
        self.assertNotIn(SESSION_KEY, other.session_state)
        context = app.session_state[SESSION_KEY]
        app.session_state[SESSION_KEY] = replace(context, last_activity=time.monotonic()-IDLE_TIMEOUT_SECONDS-1)
        app.run()
        self.assertIn("Masuk ke BI BMT", self.titles(app))
        app = self.login(app, name, password)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s", (user_id,"executive"))
            connection.commit()
        app.run()
        with self.assertRaises(ValueError):
            app.switch_page("pages/executive/home.py")
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("UPDATE app_users SET is_active=0 WHERE user_id=%s", (user_id,))
            connection.commit()
        app.run()
        self.assertIn("Masuk ke BI BMT", self.titles(app))

    def test_direct_page_execution_has_its_own_guard(self):
        # Run page bodies independently to prove the entrypoint/menu is not the guard.
        for filename, role in (("admin/upload.py","executive"), ("admin/history.py","executive"),
                               ("executive/home.py","admin")):
            path = ROOT / "pages" / filename
            app = AppTest.from_file(str(path), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(app.warning)
            self.assertFalse(app.title)
            user_id, _, _ = self.user((role,))
            principal = read_principal(user_id, connection_factory=self.factory)
            state = {}
            establish_session(state, principal)
            app.session_state[SESSION_KEY] = state[SESSION_KEY]
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(app.error)
            self.assertFalse(app.title)

    def test_anonymous_page_urls_are_not_registered(self):
        app = self.app()
        for filename in ("admin/upload.py", "admin/history.py", "executive/home.py"):
            with self.assertRaises(ValueError):
                app.switch_page("pages/" + filename)

    def test_role_removed_after_render_blocks_action(self):
        user_id, name, password = self.user()
        app = self.login(self.app(),name,password)
        from tests.test_admin_upload import workbook_bytes
        app.session_state['admin_draft']={'report_name':'Pengujian guard',
            'scope_description':'Cakupan sintetis', 'upload':('guard.xlsx',workbook_bytes())}
        app.run()
        self.assertFalse(next(button for button in app.button if button.label=='Baca & Periksa File').disabled)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM app_user_roles WHERE user_id=%s", (user_id,))
            connection.commit()
        with patch("src.etl.active_candidate.prepare_candidate") as validate:
            next(button for button in app.button if button.label=='Baca & Periksa File').click().run()
            validate.assert_not_called()
        self.assertFalse(app.exception)
        self.assertNotIn(SESSION_KEY,app.session_state)

    def test_database_failure_invalidates_session_without_driver_output(self):
        _, name, password = self.user()
        app = self.login(self.app(),name,password)
        with patch("src.auth.service.get_connection", side_effect=pymysql.OperationalError(2003,"Driver detail hidden")):
            app.run()
        self.assertFalse(app.exception)
        self.assertNotIn(SESSION_KEY,app.session_state)
        self.assertTrue(app.error)
        self.assertTrue(all("Driver" not in error.value for error in app.error))


if __name__ == "__main__":
    unittest.main()
