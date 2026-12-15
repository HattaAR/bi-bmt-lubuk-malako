import unittest
from unittest.mock import Mock

from src.auth.session import (
    AccessDenied, AuthenticationRequired, SESSION_KEY, establish_session, logout,
    require_role, require_session, IDLE_TIMEOUT_SECONDS, MAX_SESSION_SECONDS,
)
from src.auth.service import Principal


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.principal = Principal(7,"synthetic","Petugas",frozenset({"admin"}))
        self.lookup = Mock(return_value=self.principal)
        self.state = {}

    def test_establish_rotates_context_and_keeps_no_password_or_authoritative_roles(self):
        self.state.update(password="transient",sensitive_data=[1])
        establish_session(self.state,self.principal,now=10)
        self.assertEqual(set(self.state),{SESSION_KEY})
        self.assertFalse(hasattr(self.state[SESSION_KEY],"password"))
        first = self.state[SESSION_KEY].nonce
        establish_session(self.state,self.principal,now=11)
        self.assertNotEqual(first,self.state[SESSION_KEY].nonce)

    def test_unauthenticated_direct_page_or_action_is_denied(self):
        with self.assertRaises(AuthenticationRequired):
            require_role(self.state,"admin",principal_loader=self.lookup,now=20)
        self.lookup.assert_not_called()

    def test_role_is_read_from_database_each_time_not_ui_state(self):
        establish_session(self.state,self.principal,now=10)
        self.state["role"] = "executive"
        with self.assertRaises(AccessDenied):
            require_role(self.state,"executive",principal_loader=self.lookup,now=20)
        self.assertEqual(require_role(self.state,"admin",principal_loader=self.lookup,now=21).user_id,7)
        self.assertEqual(self.lookup.call_count,2)

    def test_role_withdrawal_and_deactivation_apply_on_next_guard(self):
        dual = Principal(7,"synthetic","Petugas",frozenset({"admin","executive"}))
        establish_session(self.state,dual,now=10)
        self.state["executive_data"] = [1]
        with self.assertRaises(AccessDenied):
            require_role(self.state,"executive",principal_loader=self.lookup,now=20)
        self.assertNotIn("executive_data",self.state)
        self.lookup.return_value = None
        with self.assertRaises(AuthenticationRequired):
            require_session(self.state,principal_loader=self.lookup,now=21)
        self.assertEqual(self.state,{})

    def test_idle_and_absolute_expiry_clear_sensitive_state(self):
        for clock in (10+IDLE_TIMEOUT_SECONDS,10+MAX_SESSION_SECONDS):
            establish_session(self.state,self.principal,now=10)
            self.state["sensitive"] = [1]
            with self.assertRaises(AuthenticationRequired):
                require_session(self.state,principal_loader=self.lookup,now=clock)
            self.assertEqual(self.state,{})

    def test_logout_clears_all_context_and_sessions_are_independent(self):
        other = {}
        establish_session(self.state,self.principal,now=10)
        establish_session(other,Principal(8,"other","Pimpinan",frozenset({"executive"})),now=10)
        self.assertNotEqual(self.state[SESSION_KEY].nonce,other[SESSION_KEY].nonce)
        self.state["private"] = [1]
        logout(self.state)
        self.assertEqual(self.state,{})
        self.assertEqual(other[SESSION_KEY].user_id,8)

    def test_password_change_invalidates_existing_session_immediately(self):
        initial = Principal(7,"synthetic","Petugas",frozenset({"admin"}),"digest-v1")
        changed = Principal(7,"synthetic","Petugas",frozenset({"admin"}),"digest-v2")
        establish_session(self.state,initial,now=10)
        self.state["sensitive"] = "secret"
        with self.assertRaises(AuthenticationRequired):
            require_session(self.state,principal_loader=Mock(return_value=changed),now=20)
        self.assertEqual(self.state,{})


if __name__ == "__main__":
    unittest.main()
