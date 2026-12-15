"""Browser refresh recovery; database authorization remains in session guards."""
import streamlit as st
import hashlib
from urllib.parse import urlsplit
from src.auth.browser_http import cookie_name,binding_cookie_name
from bmt_server.sessions import REGISTRY
from src.ui.shared.assets import asset_text
from src.ui.shared.paths import ASSETS

BRIDGE=st.components.v2.component('bmt_browser_session',html='<span aria-hidden="true"></span>',js=asset_text(ASSETS/'js/browser_session.js'),isolate_styles=False)


def cookie(*,binding=False):
    host=st.context.headers.get('Host','')
    if not host:return None
    scheme=urlsplit(st.context.url or '').scheme or 'http'
    try:
        name=binding_cookie_name(host,scheme) if binding else cookie_name(host,scheme)
    except ValueError:
        return None
    return st.context.cookies.get(name)


def restore(state):
    from src.auth.session import SESSION_KEY
    if SESSION_KEY not in state:
        context=REGISTRY.restore(cookie())
        if context:state[SESSION_KEY]=context


def prepare(state):
    from src.auth.session import SESSION_KEY
    raw=cookie(binding=True)
    if REGISTRY.key(raw):state['_bmt_browser_grant']=REGISTRY.issue(raw,state[SESSION_KEY])
    elif st.context.headers.get('X-Bmt-Browser-Sessions')=='1':
        state['_bmt_browser_setup_missing']=True


def recover(state):
    from src.auth.session import logout
    logout(state)
    state['_login_message']='Sesi browser belum dapat disiapkan. Silakan masuk kembali.'
    state['_browser_reload_available']=True
    st.rerun()


def finish(state):
    if state.pop('_bmt_browser_setup_missing',False):recover(state)
    grant=state.get('_bmt_browser_grant')
    if not grant:return
    # A new attempt cannot consume a prior component's sticky ready/error state.
    attempt=hashlib.sha256(grant.encode()).hexdigest()[:24]
    result=BRIDGE(data={'grant':grant},key='bmt_browser_session_bridge_'+attempt)
    if result.get('ready') is True:
        state.pop('_bmt_browser_grant',None);st.rerun()
    if result.get('ready') is False:
        recover(state)
    st.caption('Menyiapkan sesi browser…');st.stop()
