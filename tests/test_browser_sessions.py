"""Opaque browser tickets: expiry, rotation, isolation, CSRF and revocation."""
from dataclasses import replace
from http.cookies import SimpleCookie
import unittest
from unittest.mock import patch
from starlette.requests import Request
from starlette.responses import Response
from bmt_server.sessions import BrowserSessions
from src.auth.session import AuthSession,IDLE_TIMEOUT_SECONDS,MAX_SESSION_SECONDS
from src.auth import browser_http


class BrowserSessionTests(unittest.TestCase):
    def setUp(self):
        self.now=1000.;self.store=BrowserSessions(lambda:self.now,limit=8)
        self.context=AuthSession(17,'server-nonce',self.now,self.now,frozenset({'executive'}))

    def ticket(self,context=None):
        raw=self.store.anonymous();grant=self.store.issue(raw,context or self.context)
        return raw,grant,self.store.exchange(raw,grant)

    def test_rotation_one_use_and_no_identity_in_cookie(self):
        raw,grant,token=self.ticket()
        self.assertNotEqual(raw,token);self.assertIsNone(self.store.restore(raw))
        self.assertIsNone(self.store.exchange(raw,grant));self.assertEqual(self.store.restore(token),self.context)
        self.assertNotIn(token,self.store.tickets);self.assertIsNone(self.store.restore(token+'x'))

    def test_grant_is_bound_to_browser_and_expires(self):
        raw=self.store.anonymous();grant=self.store.issue(raw,self.context)
        self.assertIsNone(self.store.exchange(self.store.anonymous(),grant))
        self.now+=30;self.assertIsNone(self.store.exchange(raw,grant))

    def test_idle_and_absolute_expiry_are_not_reset_by_restore(self):
        _,_,token=self.ticket();self.now+=IDLE_TIMEOUT_SECONDS
        self.assertIsNone(self.store.restore(token))
        self.now=1000.;_,_,token=self.ticket()
        self.now=1000.+MAX_SESSION_SECONDS
        self.store.sync(replace(self.context,last_activity=self.now-1))
        self.assertIsNone(self.store.restore(token))

    def test_logout_revokes_pending_and_browser_tickets_without_other_users(self):
        _,_,one=self.ticket();other=replace(self.context,user_id=23,nonce='other')
        _,_,two=self.ticket(other);raw=self.store.anonymous();grant=self.store.issue(raw,self.context)
        self.store.revoke(self.context)
        self.assertIsNone(self.store.restore(one));self.assertIsNone(self.store.exchange(raw,grant))
        self.assertEqual(self.store.restore(two).user_id,23)

    def test_revoke_user_invalidates_all_sessions_and_grants_of_target_user_only(self):
        second_same_user=replace(self.context,nonce='second-tab')
        other_user=replace(self.context,user_id=23,nonce='other-user')
        _,_,tok1=self.ticket(self.context)
        _,_,tok2=self.ticket(second_same_user)
        _,_,tok_other=self.ticket(other_user)
        raw=self.store.anonymous();grant=self.store.issue(raw,self.context)
        self.store.revoke_user(self.context.user_id)
        self.assertIsNone(self.store.restore(tok1))
        self.assertIsNone(self.store.restore(tok2))
        self.assertIsNone(self.store.exchange(raw,grant))
        self.assertEqual(self.store.restore(tok_other).user_id,23)

    def test_touch_is_shared_but_not_a_new_login(self):
        _,_,token=self.ticket();self.now+=800
        self.store.sync(replace(self.context,last_activity=self.now))
        self.now+=800;self.assertEqual(self.store.restore(token).issued_at,1000)

    def test_registry_is_bounded(self):
        for _ in range(30):self.store.anonymous()
        self.assertLessEqual(len(self.store.tickets),8)

    def test_restored_ticket_still_requires_live_roles_and_active_account(self):
        from src.auth import session
        from src.auth.service import Principal
        from unittest.mock import Mock
        for principal,error in ((None,session.AuthenticationRequired),
                (Principal(17,'synthetic','Petugas',frozenset({'admin'})),session.AccessDenied)):
            _,_,token=self.ticket()
            state={session.SESSION_KEY:self.store.restore(token)}
            loader=Mock(return_value=principal)
            with patch.object(session,'REGISTRY',self.store),self.assertRaises(error):
                session.require_role(state,'executive',now=self.now,principal_loader=loader)
            loader.assert_called_once_with(17)
            self.assertIsNone(self.store.restore(token))

    def test_ui_auth_module_reload_preserves_session_identity_and_limiter(self):
        import subprocess
        import sys
        # Isolate reload so other tests keep their imported exception classes.
        subprocess.run([sys.executable,'-c',
            'import importlib; from src.auth import session,throttle; '
            'kind=session.AuthSession; limiter=throttle.DEFAULT_LIMITER; '
            'importlib.reload(session); importlib.reload(throttle); '
            'assert session.AuthSession is kind; assert throttle.DEFAULT_LIMITER is limiter'],check=True,capture_output=True)


class CookieHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_tab_relogin_uses_stable_binding_not_rotated_session_cookie(self):
        import time
        import secrets
        store=BrowserSessions();binding=secrets.token_urlsafe(32);old=store.anonymous()
        now=time.monotonic();one=AuthSession(9,'first',now,now,frozenset({'executive'}))
        async def exchange(context,current):
            grant=store.issue(binding,context)
            request=Request(self.scope(headers=[
                (b'cookie',('bmt_session_8549='+current+'; bmt_browser_8549='+binding).encode()),
                (b'x-bmt-session-grant',grant.encode()),(b'origin',b'http://127.0.0.1:8549')]))
            response=await browser_http.establish_browser_session(request)
            self.assertEqual(response.status_code,200)
            cookies=SimpleCookie();cookies.load(response.headers['set-cookie'])
            return cookies['bmt_session_8549'].value
        with patch.object(browser_http,'REGISTRY',store):
            first=await exchange(one,old)
            store.revoke(one)
            two=replace(one,nonce='second')
            second=await exchange(two,first)
        self.assertNotEqual(first,second)
        self.assertIsNone(store.restore(first))
        self.assertEqual(store.restore(second),two)

    async def test_session_cookie_alone_cannot_substitute_for_binding_cookie(self):
        import time
        store=BrowserSessions();raw=store.anonymous();now=time.monotonic()
        grant=store.issue(raw,AuthSession(9,'test',now,now,frozenset({'admin'})))
        request=Request(self.scope(headers=[(b'cookie',('bmt_session_8549='+raw).encode()),
            (b'x-bmt-session-grant',grant.encode()),(b'origin',b'http://127.0.0.1:8549')]))
        with patch.object(browser_http,'REGISTRY',store):
            self.assertEqual((await browser_http.establish_browser_session(request)).status_code,403)

    def test_cookie_names_include_default_https_and_explicit_port(self):
        self.assertEqual(browser_http.cookie_name('bmt.example','https'),'bmt_session_443')
        self.assertEqual(browser_http.cookie_name('127.0.0.1:8549'),'bmt_session_8549')

    def scope(self,host='127.0.0.1:8549',scheme='http',headers=(),method='POST'):
        return dict(type='http',http_version='1.1',method=method,scheme=scheme,path='/bmt/session',raw_path=b'/bmt/session',query_string=b'',server=('127.0.0.1',8549),client=('127.0.0.1',1),headers=[(b'host',host.encode()),*headers])

    async def test_cookie_flags_and_origin_check_then_replay_denied(self):
        store=BrowserSessions();raw=store.anonymous()
        import time
        now=time.monotonic();ctx=AuthSession(9,'nonce',now,now,frozenset({'admin'}));grant=store.issue(raw,ctx)
        headers=[(b'cookie',('bmt_session_8549='+raw+'; bmt_browser_8549='+raw).encode()),(b'x-bmt-session-grant',grant.encode())]
        with patch.object(browser_http,'REGISTRY',store):
            rejected=await browser_http.establish_browser_session(Request(self.scope(headers=[*headers,(b'origin',b'http://evil.example')])))
            self.assertEqual(rejected.status_code,403)
            request=Request(self.scope(headers=[*headers,(b'origin',b'http://127.0.0.1:8549')]))
            response=await browser_http.establish_browser_session(request)
            self.assertEqual(response.status_code,200)
            cookie=SimpleCookie();cookie.load(response.headers['set-cookie']);item=cookie['bmt_session_8549']
            self.assertTrue(item['httponly']);self.assertEqual(item['samesite'],'strict');self.assertFalse(item['secure'])
            self.assertEqual(response.headers['cache-control'],'no-store')
            self.assertEqual((await browser_http.establish_browser_session(request)).status_code,403)

    async def test_nonlocal_plain_http_cannot_establish_cookie(self):
        response=await browser_http.establish_browser_session(Request(self.scope(host='bmt.example',headers=[(b'origin',b'http://bmt.example')])))
        self.assertEqual(response.status_code,403)
        self.assertIn('Secure',browser_http.cookie_header('bmt','opaque',True))

    async def test_document_bootstrap_is_httponly_no_store(self):
        async def app(scope,receive,send):await Response('ok')(scope,receive,send)
        messages=[]
        async def send(message):messages.append(message)
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        await browser_http.BrowserCookieMiddleware(app)(self.scope(headers=[(b'accept',b'text/html')],method='GET'),receive,send)
        headers=dict(messages[0]['headers'])
        self.assertIn(b'HttpOnly',headers[b'set-cookie']);self.assertEqual(headers[b'cache-control'],b'no-store')
        self.assertIn(b'bmt_browser_8549=',headers[b'set-cookie'])
        self.assertNotIn(b'bmt_session_8549=',headers[b'set-cookie'])

    async def test_document_keeps_binding_and_deletes_revoked_auth_cookie(self):
        import time
        store=BrowserSessions();raw=store.anonymous();now=time.monotonic()
        context=AuthSession(9,'revoked',now,now,frozenset({'executive'}))
        token=store.exchange(raw,store.issue(raw,context));store.revoke(context)
        messages=[]
        async def app(scope,receive,send):await Response('ok')(scope,receive,send)
        async def send(message):messages.append(message)
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        scope=self.scope(method='GET',headers=[(b'accept',b'text/html'),
            (b'cookie',('bmt_session_8549='+token+'; bmt_browser_8549='+'a'*43).encode())])
        with patch.object(browser_http,'REGISTRY',store):
            await browser_http.BrowserCookieMiddleware(app)(scope,receive,send)
        cookies=[v for k,v in messages[0]['headers'] if k==b'set-cookie']
        self.assertEqual(len(cookies),1)
        self.assertIn(b'bmt_session_8549=',cookies[0]);self.assertIn(b'Max-Age=0',cookies[0])

    async def test_websocket_marker_is_server_owned(self):
        observed=[]
        async def app(scope,receive,send):observed.extend(scope['headers'])
        scope=dict(type='websocket',headers=[(b'x-bmt-browser-sessions',b'0')])
        await browser_http.BrowserCookieMiddleware(app)(scope,None,None)
        self.assertEqual(observed,[(b'x-bmt-browser-sessions',b'1')])

    async def test_malformed_host_header_fails_closed_without_server_error(self):
        async def app(scope,receive,send):await Response('ok')(scope,receive,send)
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        for bad_host in ('bad:port','localhost:99999','127.0.0.1@evil.example','127.0.0.1/path',''):
            with self.subTest(host=bad_host):
                self.assertFalse(browser_http.permitted(bad_host,'http'))
                self.assertFalse(browser_http.permitted(bad_host,'https'))
                request=Request(self.scope(host=bad_host,headers=[(b'origin',f'http://{bad_host}'.encode())]))
                response=await browser_http.establish_browser_session(request)
                self.assertEqual(response.status_code,403)
                messages=[]
                async def send(message):messages.append(message)
                await browser_http.BrowserCookieMiddleware(app)(
                    self.scope(host=bad_host,headers=[(b'accept',b'text/html')],method='GET'),
                    receive,send,
                )
                self.assertEqual(messages[0]['status'],200)
                self.assertFalse([v for k,v in messages[0]['headers'] if k==b'set-cookie'])
