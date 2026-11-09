from functools import partial
import os
import secrets
import unittest
from unittest.mock import patch
import uuid

import pymysql

from src.auth.passwords import hash_password
from src.auth.service import AuthenticationUnavailable, LoginFailed, authenticate, read_principal
from src.auth.session import AccessDenied, SESSION_KEY, establish_session, require_role, require_session
from src.auth.actions import read_upload_history, read_executive_kpis, validate_local_sources
from src.auth.throttle import AttemptLimiter
from src.database.executive_accounts import AccountCreationError, create_executive
from tests.mysql_support import create_test_database, get_test_connection, test_database_name


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS")=="1","Dedicated test DB required")
class AuthMySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_database_name()
        cls.db_name = "bi_bmt_test_auth_"+uuid.uuid4().hex
        create_test_database(cls.db_name)
        cls.factory = staticmethod(partial(get_test_connection,database=cls.db_name))

    def setUp(self):
        self.limiter = AttemptLimiter()

    def user(self, roles=("admin",),active=True):
        username,password = "operator_"+uuid.uuid4().hex,secrets.token_urlsafe(32)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO app_users(username,password_hash,display_name,is_active) VALUES(%s,%s,%s,%s)",
                               (username,hash_password(password),"Petugas sintetis",active))
                user_id=cursor.lastrowid
                for role in roles:
                    cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)",(user_id,role))
            connection.commit()
        return user_id,username,password

    def login(self, username,password,**kwargs):
        return authenticate(username,password,connection_factory=self.factory,limiter=self.limiter,**kwargs)

    def test_active_single_and_explicit_dual_roles(self):
        for roles in (("admin",),("executive",),("admin","executive")):
            user_id,username,password=self.user(roles)
            principal=self.login(username,password)
            self.assertEqual(principal.user_id,user_id)
            self.assertEqual(principal.roles,frozenset(roles))
            self.assertFalse(hasattr(principal,"password_hash"))

    def test_wrong_missing_inactive_and_roleless_login_have_same_error(self):
        _,valid,pw=self.user()
        _,inactive,disabled_pw=self.user(active=False)
        _,no_roles,no_role_pw=self.user(roles=())
        messages=[]
        for username,password in ((valid,secrets.token_urlsafe(32)),("missing_"+uuid.uuid4().hex,pw),
                                  (inactive,disabled_pw),(no_roles,no_role_pw)):
            with self.assertRaises(LoginFailed) as error:
                self.login(username,password)
            messages.append(str(error.exception))
        self.assertEqual(len(set(messages)),1)

    def test_throttle_normalizes_username_and_survives_new_session(self):
        _,username,password=self.user()
        for _ in range(5):
            with self.assertRaises(LoginFailed):
                self.login(username.upper(),secrets.token_urlsafe(32),now=100)
        with self.assertRaises(LoginFailed):
            self.login(username,password,now=101)
        self.assertEqual(self.login(username,password,now=401).roles,frozenset({"admin"}))

    def test_guard_detects_role_revocation_and_disabled_account(self):
        user_id,username,password=self.user(("admin","executive"))
        state={}
        establish_session(state,self.login(username,password),now=10)
        loader=lambda value:read_principal(value,connection_factory=self.factory)
        self.assertIn("executive",require_role(state,"executive",principal_loader=loader,now=20).roles)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM app_user_roles WHERE user_id=%s AND role_code=%s",(user_id,"executive"))
            connection.commit()
        with self.assertRaises(AccessDenied):
            require_role(state,"executive",principal_loader=loader,now=21)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("UPDATE app_users SET is_active=0 WHERE user_id=%s",(user_id,))
            connection.commit()
        with self.assertRaises(PermissionError):
            require_session(state,principal_loader=loader,now=22)
        self.assertEqual(state,{})

    def test_authenticated_admin_creates_only_executive_and_rejects_duplicate(self):
        _,admin,password=self.user()
        name,new_pw="pimpinan_"+uuid.uuid4().hex,secrets.token_urlsafe(32)
        user_id=create_executive(admin,password,name,"Pimpinan sintetis",new_pw,
                                 connection_factory=self.factory,limiter=self.limiter)
        self.assertEqual(self.login(name,new_pw).roles,frozenset({"executive"}))
        with self.assertRaises(AccountCreationError):
            create_executive(admin,password,name.upper(),"Tidak ditimpa",secrets.token_urlsafe(32),
                             connection_factory=self.factory,limiter=self.limiter)
        self.assertEqual(self.login(name,new_pw).user_id,user_id)

    def test_executive_cannot_create_an_account(self):
        _,executive,password=self.user(("executive",))
        with self.assertRaises(PermissionError):
            create_executive(executive,password,"pimpinan_"+uuid.uuid4().hex,"Pimpinan",secrets.token_urlsafe(32),
                             connection_factory=self.factory,limiter=self.limiter)

    def test_creation_failure_rolls_back_new_user(self):
        _,admin,password=self.user()
        target="pimpinan_"+uuid.uuid4().hex

        def invalid_role(cursor,user_id):
            cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)",(user_id,"INVALID_TEST_ROLE"))

        with patch("src.database.executive_accounts._insert_executive_role",side_effect=invalid_role):
            with self.assertRaises(pymysql.MySQLError):
                create_executive(admin,password,target,"Pimpinan",secrets.token_urlsafe(32),
                                 connection_factory=self.factory,limiter=self.limiter)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) AS n FROM app_users WHERE username=%s",(target,))
                self.assertEqual(cursor.fetchone()["n"],0)

    def test_creation_rechecks_admin_under_transaction_lock(self):
        user_id, admin, password = self.user()
        actor = self.login(admin,password)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM app_user_roles WHERE user_id=%s", (user_id,))
            connection.commit()
        with patch("src.database.executive_accounts.authenticate",return_value=actor):
            with self.assertRaises(AccessDenied):
                create_executive(admin,password,"pimpinan_"+uuid.uuid4().hex,"Pimpinan",secrets.token_urlsafe(32),
                                 connection_factory=self.factory,limiter=self.limiter)

    def test_bad_admin_password_never_creates_target(self):
        _, admin, _ = self.user()
        with patch("src.database.executive_accounts.active_write_transaction") as transaction:
            with self.assertRaises(LoginFailed):
                create_executive(admin,secrets.token_urlsafe(32),"pimpinan_"+uuid.uuid4().hex,
                                 "Pimpinan",secrets.token_urlsafe(32),connection_factory=self.factory,limiter=self.limiter)
            transaction.assert_not_called()

    def test_database_error_is_sanitized_and_never_authenticates(self):
        def unavailable():
            raise pymysql.OperationalError(2003,"Synthetic driver details must be hidden")

        with self.assertRaises(AuthenticationUnavailable) as error:
            authenticate("synthetic",secrets.token_urlsafe(32),connection_factory=unavailable,limiter=self.limiter)
        self.assertNotIn("driver",str(error.exception))

    def test_actions_use_database_roles_despite_forged_ui_state(self):
        for action, roles in ((read_upload_history,("executive",)),
                              (validate_local_sources,("executive",)),
                              (read_executive_kpis,("admin",))):
            _, username, password = self.user(roles)
            state = {"role":"admin", "is_active":True}
            establish_session(state,self.login(username,password))
            state["roles"] = {"admin","executive"}
            with patch("src.auth.service.get_connection",self.factory), \
                    patch("src.auth.actions.get_connection") as data_connection, \
                    patch("src.etl.active_candidate.prepare_candidate") as prepare:
                with self.assertRaises(AccessDenied):
                    action(state)
                data_connection.assert_not_called()
                prepare.assert_not_called()

    def test_admin_action_rechecks_deactivation_after_page_access(self):
        user_id, username, password = self.user()
        state = {}
        establish_session(state,self.login(username,password))
        with patch("src.auth.service.get_connection",self.factory):
            self.assertEqual(read_upload_history(state,connection_factory=self.factory),[])
            with self.factory() as connection:
                with connection.cursor() as cursor:
                    cursor.execute("UPDATE app_users SET is_active=0 WHERE user_id=%s", (user_id,))
                connection.commit()
            with patch("src.etl.active_candidate.prepare_candidate") as prepare:
                with self.assertRaises(PermissionError):
                    validate_local_sources(state)
                prepare.assert_not_called()
        self.assertNotIn(SESSION_KEY,state)


class LimiterTests(unittest.TestCase):
    def test_global_limit_and_expiry_without_auth_result_cache(self):
        limiter=AttemptLimiter(attempts=5,global_attempts=2,window_seconds=30)
        self.assertTrue(limiter.reserve("one",now=1))
        self.assertTrue(limiter.reserve("two",now=1))
        self.assertFalse(limiter.reserve("three",now=2))
        self.assertTrue(limiter.reserve("three",now=32))


if __name__=="__main__":
    unittest.main()
