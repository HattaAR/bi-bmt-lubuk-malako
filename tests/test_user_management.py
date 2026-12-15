"""Automated tests for Admin Manajemen Pengguna: CRUD, Argon2id, guards, login integration, and AppTest UI."""

import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from streamlit.testing.v1 import AppTest

from src.auth.admin_actions import (
    create_admin_user,
    read_admin_users,
    reset_admin_user_password,
    update_admin_user,
)
from src.auth.service import LoginFailed, authenticate, read_principal
from src.auth.session import AccessDenied, AuthenticationRequired, SESSION_KEY, establish_session, require_session
from src.auth.throttle import AttemptLimiter
from src.database.connection import get_connection
from src.database.user_management import UserManagementError, update_user
from tests import test_auth_mysql as authfixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated MySQL test DB required")
class UserManagementMySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = "bi_bmt_test_users_" + uuid.uuid4().hex[:20]
        create_test_database(cls.db)
        cls.factory = staticmethod(lambda: get_test_connection(database=cls.db))

    @classmethod
    def tearDownClass(cls):
        name = test_database_name(cls.db)
        with get_connection(database="information_schema") as connection:
            with connection.cursor() as cursor:
                cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")

    def setUp(self):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM app_user_roles")
                cursor.execute("DELETE FROM app_users")
            connection.commit()
        self.admin_id, self.admin_user, self.admin_pw = authfixtures.AuthMySQLTests.user(
            SimpleNamespace(factory=self.factory), ("admin",)
        )
        self.exec_id, self.exec_user, self.exec_pw = authfixtures.AuthMySQLTests.user(
            SimpleNamespace(factory=self.factory), ("executive",)
        )
        self.admin_state = {}
        self.exec_state = {}
        establish_session(self.admin_state, read_principal(self.admin_id, connection_factory=self.factory))
        establish_session(self.exec_state, read_principal(self.exec_id, connection_factory=self.factory))
        for target in ("src.auth.service.get_connection", "src.auth.admin_actions.get_connection"):
            p = patch(target, self.factory)
            p.start()
            self.addCleanup(p.stop)

    def _login(self, username, password):
        return authenticate(username, password, connection_factory=self.factory, limiter=AttemptLimiter())

    def test_list_users_filters_and_never_exposes_password_hash(self):
        all_users = read_admin_users(self.admin_state, connection_factory=self.factory)
        self.assertEqual(all_users["summary"]["total"], 2)
        self.assertEqual(all_users["summary"]["active"], 2)
        self.assertEqual(all_users["summary"]["admin_active"], 1)
        self.assertEqual(all_users["summary"]["executive_active"], 1)
        self.assertNotIn("password_hash", str(all_users))
        self.assertNotIn("$argon2id$", str(all_users))

        admins = read_admin_users(self.admin_state, role="admin", connection_factory=self.factory)
        self.assertEqual([u["user_id"] for u in admins["rows"]], [self.admin_id])

        matched = read_admin_users(self.admin_state, search=self.exec_user, connection_factory=self.factory)
        self.assertEqual([u["user_id"] for u in matched["rows"]], [self.exec_id])

    def test_non_admin_denied_all_user_management_actions(self):
        with self.assertRaises(AccessDenied):
            read_admin_users(self.exec_state, connection_factory=self.factory)
        with self.assertRaises(AccessDenied):
            create_admin_user(
                self.exec_state,
                username="baru_denied",
                display_name="Tidak Boleh",
                password="password1",
                confirm_password="password1",
                role_code="executive",
                connection_factory=self.factory,
            )
        with self.assertRaises(AccessDenied):
            update_admin_user(
                self.exec_state,
                self.admin_id,
                display_name="Hack",
                role_code="executive",
                is_active=False,
                connection_factory=self.factory,
            )
        with self.assertRaises(AccessDenied):
            reset_admin_user_password(
                self.exec_state,
                self.admin_id,
                new_password="password2",
                confirm_password="password2",
                connection_factory=self.factory,
            )

    def test_create_validation_duplicate_username_and_login_with_new_account(self):
        for bad_username in ("", "AdminUpper", "ada spasi", "bad-dash", "_leading"):
            with self.subTest(bad_username=bad_username), self.assertRaises(UserManagementError) as caught:
                create_admin_user(
                    self.admin_state,
                    username=bad_username,
                    display_name="Nama Sah",
                    password="password1",
                    confirm_password="password1",
                    role_code="executive",
                    connection_factory=self.factory,
                )
            self.assertEqual(caught.exception.code, "USERNAME_INVALID")

        with self.assertRaises(UserManagementError) as short_pw:
            create_admin_user(
                self.admin_state,
                username="user_pendek",
                display_name="Nama Sah",
                password="1234567",
                confirm_password="1234567",
                role_code="executive",
                connection_factory=self.factory,
            )
        self.assertEqual(short_pw.exception.code, "PASSWORD_INVALID")

        with self.assertRaises(UserManagementError) as mismatch:
            create_admin_user(
                self.admin_state,
                username="user_beda",
                display_name="Nama Sah",
                password="password1",
                confirm_password="password2",
                role_code="executive",
                connection_factory=self.factory,
            )
        self.assertEqual(mismatch.exception.code, "PASSWORD_MISMATCH")

        created = create_admin_user(
            self.admin_state,
            username="pimpinan_uji",
            display_name="Pimpinan Uji",
            password="sandi123",
            confirm_password="sandi123",
            role_code="executive",
            connection_factory=self.factory,
        )
        self.assertEqual(created["username"], "pimpinan_uji")
        self.assertEqual(created["role_code"], "executive")
        self.assertTrue(created["is_active"])
        self.assertNotIn("password_hash", created)

        # Duplicate username rejected.
        with self.assertRaises(UserManagementError) as dup:
            create_admin_user(
                self.admin_state,
                username="pimpinan_uji",
                display_name="Duplikat",
                password="sandi123",
                confirm_password="sandi123",
                role_code="executive",
                connection_factory=self.factory,
            )
        self.assertEqual(dup.exception.code, "USERNAME_EXISTS")

        # Verify Argon2id hash stored and login works with 8-character password.
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT password_hash FROM app_users WHERE user_id=%s", (created["user_id"],))
                self.assertTrue(cursor.fetchone()["password_hash"].startswith("$argon2id$"))
        principal = self._login("pimpinan_uji", "sandi123")
        self.assertEqual(principal.user_id, created["user_id"])
        self.assertEqual(principal.roles, frozenset({"executive"}))

    def test_deactivate_blocks_login_reset_password_and_self_last_admin_protections(self):
        # Self-deactivate and self-demote must be rejected.
        with self.assertRaises(UserManagementError) as self_off:
            update_admin_user(
                self.admin_state,
                self.admin_id,
                display_name="Admin",
                role_code="admin",
                is_active=False,
                connection_factory=self.factory,
            )
        self.assertEqual(self_off.exception.code, "SELF_DEACTIVATE_FORBIDDEN")

        with self.assertRaises(UserManagementError) as self_demote:
            update_admin_user(
                self.admin_state,
                self.admin_id,
                display_name="Admin",
                role_code="executive",
                is_active=True,
                connection_factory=self.factory,
            )
        self.assertEqual(self_demote.exception.code, "SELF_DEMOTE_FORBIDDEN")

        # Create second admin, then deactivate & reactivate, then reset password.
        second = create_admin_user(
            self.admin_state,
            username="admin_kedua",
            display_name="Admin Kedua",
            password="awal1234",
            confirm_password="awal1234",
            role_code="admin",
            connection_factory=self.factory,
        )
        self.assertEqual(self._login("admin_kedua", "awal1234").user_id, second["user_id"])

        # Deactivating second admin is allowed because first admin remains active.
        updated = update_admin_user(
            self.admin_state,
            second["user_id"],
            display_name="Admin Kedua Nonaktif",
            role_code="executive",
            is_active=False,
            connection_factory=self.factory,
        )
        self.assertFalse(updated["is_active"])
        self.assertEqual(updated["role_code"], "executive")

        # Deactivated user cannot log in and read_principal returns None.
        with self.assertRaises(LoginFailed):
            self._login("admin_kedua", "awal1234")
        self.assertIsNone(read_principal(second["user_id"], connection_factory=self.factory))

        # Reset password + reactivate -> old password fails, new password succeeds.
        # Also verify SEC-01: active session & browser ticket of target user are invalidated on reset/deactivation.
        from bmt_server.sessions import REGISTRY
        victim_state = {}
        # Reactivate temporarily to establish a live victim session + browser cookie ticket.
        update_admin_user(
            self.admin_state,
            second["user_id"],
            display_name="Admin Kedua Aktif",
            role_code="executive",
            is_active=True,
            connection_factory=self.factory,
        )
        victim_principal = self._login("admin_kedua", "awal1234")
        establish_session(victim_state, victim_principal)
        raw_cookie = REGISTRY.anonymous()
        victim_token = REGISTRY.exchange(raw_cookie, REGISTRY.issue(raw_cookie, victim_state[SESSION_KEY]))
        self.assertIsNotNone(REGISTRY.restore(victim_token))

        # Reset password -> existing session_state AND REGISTRY ticket immediately fail!
        reset = reset_admin_user_password(
            self.admin_state,
            second["user_id"],
            new_password="barupass9",
            confirm_password="barupass9",
            connection_factory=self.factory,
        )
        self.assertTrue(reset["password_reset"])
        self.assertNotIn("password_hash", reset)
        self.assertIsNone(REGISTRY.restore(victim_token))
        with self.assertRaises(AuthenticationRequired):
            require_session(victim_state, principal_loader=lambda uid: read_principal(uid, connection_factory=self.factory))

        # New session after password reset, then deactivate + reactivate -> old browser ticket stays revoked!
        relogged = self._login("admin_kedua", "barupass9")
        establish_session(victim_state, relogged)
        raw_cookie2 = REGISTRY.anonymous()
        victim_token2 = REGISTRY.exchange(raw_cookie2, REGISTRY.issue(raw_cookie2, victim_state[SESSION_KEY]))
        update_admin_user(
            self.admin_state,
            second["user_id"],
            display_name="Admin Kedua Nonaktif",
            role_code="executive",
            is_active=False,
            connection_factory=self.factory,
        )
        self.assertIsNone(REGISTRY.restore(victim_token2))
        update_admin_user(
            self.admin_state,
            second["user_id"],
            display_name="Pimpinan Aktif Lagi",
            role_code="executive",
            is_active=True,
            connection_factory=self.factory,
        )
        self.assertIsNone(REGISTRY.restore(victim_token2))
        with self.assertRaises(LoginFailed):
            self._login("admin_kedua", "awal1234")
        relogged = self._login("admin_kedua", "barupass9")
        self.assertEqual(relogged.user_id, second["user_id"])
        self.assertEqual(relogged.roles, frozenset({"executive"}))

        # Verify last-active-admin guard when only one active admin remains (direct service call).
        with self.assertRaises(UserManagementError) as last_guard:
            update_user(
                self.admin_id,
                self.admin_id,
                display_name="Admin",
                role_code="admin",
                is_active=False,
                connection_factory=self.factory,
            )
        self.assertEqual(last_guard.exception.code, "SELF_DEACTIVATE_FORBIDDEN")

    def test_admin_users_ui_create_edit_reset_and_executive_route_blocked(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
        app.session_state[SESSION_KEY] = self.admin_state[SESSION_KEY]
        app.run()
        app.switch_page("pages/admin/users.py").run()
        self.assertFalse(app.exception)
        self.assertFalse(any("hapus" in (b.label or "").lower() for b in app.button))

        # Open create modal and add a new executive user via form (SEC-03: no persistent password keys).
        app.button(key="au_open_create").click().run()
        self.assertFalse(app.exception)
        next(w for w in app.text_input if w.label == "Username *").set_value("pimpinan_ui")
        next(w for w in app.text_input if w.label == "Nama Tampilan *").set_value("Pimpinan UI")
        next(w for w in app.selectbox if w.label == "Peran *").select("executive")
        pw_input = next(w for w in app.text_input if w.label == "Kata Sandi *")
        pw_confirm = next(w for w in app.text_input if w.label == "Konfirmasi Kata Sandi *")
        self.assertEqual(pw_input.max_chars, 1024)
        self.assertEqual(pw_confirm.max_chars, 1024)
        pw_input.set_value("sandiui8")
        pw_confirm.set_value("sandiui8")
        next(b for b in app.form_submit_button if b.label == "Simpan Pengguna").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("@pimpinan_ui" in s.value for s in app.success))
        values = list(app.session_state._state.filtered_state.values())
        runtime_state = app.session_state._state._state
        internal = list(runtime_state._old_state.values()) + [w.string_value for w in runtime_state.get_widget_states()]
        self.assertFalse(any(isinstance(v, str) and v == "sandiui8" for v in values + internal))
        new_principal = self._login("pimpinan_ui", "sandiui8")
        new_uid = new_principal.user_id

        # Open edit modal for self -> role & active controls must be disabled.
        app.button(key=f"au_edit_{self.admin_id}").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.selectbox(key=f"au_edit_role_{self.admin_id}").disabled)
        self.assertTrue(app.checkbox(key=f"au_edit_active_{self.admin_id}").disabled)
        app.button(key=f"au_edit_cancel_{self.admin_id}").click().run()

        # Open edit modal for new user -> deactivate account.
        app.button(key=f"au_edit_{new_uid}").click().run()
        app.text_input(key=f"au_edit_display_{new_uid}").set_value("Pimpinan UI Nonaktif").run()
        app.checkbox(key=f"au_edit_active_{new_uid}").uncheck().run()
        app.button(key=f"au_edit_submit_{new_uid}").click().run()
        self.assertFalse(app.exception)
        with self.assertRaises(LoginFailed):
            self._login("pimpinan_ui", "sandiui8")

        # Open password reset modal for new user -> set new password via form.
        app.button(key=f"au_pw_{new_uid}").click().run()
        new_pw = next(w for w in app.text_input if w.label == "Kata Sandi Baru *")
        new_pw_confirm = next(w for w in app.text_input if w.label == "Konfirmasi Kata Sandi Baru *")
        self.assertEqual(new_pw.max_chars, 1024)
        self.assertEqual(new_pw_confirm.max_chars, 1024)
        new_pw.set_value("resetui99")
        new_pw_confirm.set_value("resetui99")
        next(b for b in app.form_submit_button if b.label == "Simpan Kata Sandi Baru").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("berhasil diperbarui" in s.value for s in app.success))
        values = list(app.session_state._state.filtered_state.values())
        runtime_state = app.session_state._state._state
        internal = list(runtime_state._old_state.values()) + [w.string_value for w in runtime_state.get_widget_states()]
        self.assertFalse(any(isinstance(v, str) and v == "resetui99" for v in values + internal))

        # Re-activate and verify login with new reset password.
        update_admin_user(
            self.admin_state,
            new_uid,
            display_name="Pimpinan UI Aktif",
            role_code="executive",
            is_active=True,
            connection_factory=self.factory,
        )
        self.assertEqual(self._login("pimpinan_ui", "resetui99").user_id, new_uid)

        # Executive cannot switch to pages/admin/users.py, and direct access is guarded.
        exec_app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
        exec_app.session_state[SESSION_KEY] = self.exec_state[SESSION_KEY]
        exec_app.run()
        with self.assertRaises(ValueError):
            exec_app.switch_page("pages/admin/users.py")

        direct = AppTest.from_file(str(ROOT / "pages/admin/users.py"), default_timeout=20).run()
        self.assertTrue(direct.warning)


if __name__ == "__main__":
    unittest.main()
