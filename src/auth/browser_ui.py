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


def _setup_markup():
    return (
        '<style>'
        'body:has(.bmt-session-setup) [data-testid="stAppViewContainer"],'
        'body:has(.bmt-session-setup) [data-testid="stMain"]{background:#f4f7f5!important;}'
        'body:has(.bmt-session-setup) [data-testid="stHeader"],'
        'body:has(.bmt-session-setup) [data-testid="stSidebar"]{display:none!important;}'
        '.bmt-session-setup{min-height:calc(100dvh - 80px);display:grid;place-items:center;'
        'font-family:Inter,"Segoe UI",Arial,sans-serif;color:#182323;}'
        '.bmt-session-card{display:flex;flex-direction:column;align-items:center;gap:10px;'
        'padding:24px 32px;border:1px solid #e2e8e5;border-radius:14px;background:#fff;'
        'box-shadow:0 4px 18px rgba(15,23,42,.05);text-align:center;}'
        '.bmt-session-spinner{width:24px;height:24px;border:2.5px solid #dce7e2;'
        'border-top-color:#145844;border-radius:50%;animation:bmt-spin .7s linear infinite;}'
        '.bmt-session-card strong{font-size:14px;font-weight:650;letter-spacing:-.2px;}'
        '.bmt-session-card span{font-size:12px;color:#485d54;}'
        '@keyframes bmt-spin{to{transform:rotate(360deg);}}'
        '@media(prefers-reduced-motion:reduce){.bmt-session-spinner{animation:none;}}'
        '</style>'
        '<div class="bmt-session-setup" role="status" aria-live="polite">'
        '<div class="bmt-session-card"><div class="bmt-session-spinner" aria-hidden="true"></div>'
        '<strong>BI BMT Lubuk Malako</strong>'
        '<span>Menyiapkan ruang kerja…</span></div></div>'
    )


def finish(state):
    if state.pop('_bmt_browser_setup_missing',False):recover(state)
    grant=state.get('_bmt_browser_grant')
    if not grant:return
    # A new attempt cannot consume a prior component's sticky ready/error state.
    attempt=hashlib.sha256(grant.encode()).hexdigest()[:24]
    slot=st.empty()
    with slot.container():
        result=BRIDGE(data={'grant':grant},key='bmt_browser_session_bridge_'+attempt)
        if result.get('ready') is True:
            state.pop('_bmt_browser_grant',None)
        elif result.get('ready') is False:
            recover(state)
        else:
            st.html(_setup_markup())
            st.stop()
    slot.empty()
