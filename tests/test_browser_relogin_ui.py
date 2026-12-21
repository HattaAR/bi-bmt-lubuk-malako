"""Failed setup must return to the real login flow, never a dead-end alert."""
import unittest
from unittest.mock import Mock,patch
from src.auth import browser_ui
from src.auth.session import SESSION_KEY,AuthSession

class Rerun(BaseException):pass

class BrowserReloginUITests(unittest.TestCase):
    def test_each_attempt_has_its_own_component_result_key(self):
        bridge=Mock(return_value={})
        with patch.object(browser_ui,'BRIDGE',bridge),patch.object(browser_ui.st,'stop',side_effect=Rerun):
            for grant in ('first-one-use-grant','second-one-use-grant'):
                with self.assertRaises(Rerun):browser_ui.finish({'_bmt_browser_grant':grant})
        keys=[c.kwargs['key'] for c in bridge.call_args_list]
        self.assertNotEqual(*keys)
        self.assertTrue(all('one-use-grant' not in key for key in keys))

    def test_launcher_missing_binding_cannot_skip_setup(self):
        from types import SimpleNamespace
        state={SESSION_KEY:AuthSession(9,'synthetic',1,1,frozenset({'executive'}))}
        context=SimpleNamespace(headers={'Host':'127.0.0.1:8551','X-Bmt-Browser-Sessions':'1'},
                                url='http://127.0.0.1:8551/pimpinan',cookies={})
        with patch.object(browser_ui.st,'context',context):browser_ui.prepare(state)
        self.assertTrue(state['_bmt_browser_setup_missing'])
        with patch.object(browser_ui.st,'rerun',side_effect=Rerun):
            with self.assertRaises(Rerun):browser_ui.finish(state)
        self.assertNotIn(SESSION_KEY,state)

    def test_setup_failure_revokes_context_then_reruns_to_login(self):
        context=AuthSession(9,'synthetic',1,1,frozenset({'executive'}))
        state={SESSION_KEY:context,'_bmt_browser_grant':'synthetic-grant'}
        with patch.object(browser_ui,'BRIDGE',return_value={'ready':False}), \
             patch.object(browser_ui.st,'rerun',side_effect=Rerun), \
             patch.object(browser_ui.st,'stop',side_effect=AssertionError('Dead end')):
            with self.assertRaises(Rerun):browser_ui.finish(state)
        self.assertNotIn(SESSION_KEY,state)
        self.assertNotIn('_bmt_browser_grant',state)
        self.assertIn('Sesi browser',state['_login_message'])

    def test_setup_success_clears_grant_without_extra_rerun(self):
        context=AuthSession(9,'synthetic',1,1,frozenset({'executive'}))
        state={SESSION_KEY:context,'_bmt_browser_grant':'synthetic-grant'}
        with patch.object(browser_ui,'BRIDGE',return_value={'ready':True}), \
             patch.object(browser_ui.st,'rerun',side_effect=AssertionError('Extra rerun not needed')), \
             patch.object(browser_ui.st,'stop',side_effect=AssertionError('Should continue render')):
            browser_ui.finish(state)
        self.assertEqual(state[SESSION_KEY],context)
        self.assertNotIn('_bmt_browser_grant',state)
