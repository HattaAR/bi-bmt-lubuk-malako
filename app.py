import streamlit as st
import os
from pathlib import Path

from src.auth.ui import entry_principal

PAGES = Path(__file__).resolve().parent / "pages"

def main():
    st.set_page_config(page_title="BMT Lubuk Malako BI System", layout="wide", initial_sidebar_state="expanded")
    # The public shell is styled before authentication I/O or sidebar markup.
    from src.ui.executive.layout import load_styles
    load_styles()
    if (os.getenv('BI_BMT_DEMO_MODE')=='1' and
            os.getenv('DB_NAME','').startswith('bi_bmt_demo_admin_')):
        st.html('<span role="status" class="bmt-demo-marker" style="position:fixed;top:8px;right:24px;z-index:1002;padding:5px 10px;border:1px solid #99d6cb;border-radius:6px;background:#ecfdf5;color:#14564b;font:600 12px/1.4 sans-serif;pointer-events:none">Data Demo · seluruh data fiktif</span>')
    principal = entry_principal()
    if principal is None:
        return
    from src.ui.shared.routes import ROUTES
    pages = {}
    for role,label in (('admin','Admin'),('executive','Pimpinan')):
        if role in principal.roles:
            pages[label]=[
                st.Page(PAGES/source,title=title,url_path=url,
                        default=index==0 and (role=='admin' or 'admin' not in principal.roles))
                for index,(source,title,url) in enumerate(ROUTES[role])
            ]
    def denied():
        st.error('Anda tidak memiliki akses ke halaman ini.')
    denied_routes=[st.Page(denied,title=title,url_path=url) for role,group in ROUTES.items()
                   if role not in principal.roles for _,title,url in group]
    if denied_routes:pages['Akses']=denied_routes
    navigation = st.navigation(pages, position="hidden")
    if st.session_state.pop('_bmt_login_routing',False):
        allowed=[page for group,pages_for_role in pages.items() if group!='Akses' for page in pages_for_role]
        if navigation not in allowed:
            # A different role must leave the prior user's URL after setup.
            # Refresh/direct access still uses the usual guards; no role bypass.
            st.switch_page(allowed[0])
    if "executive" in principal.roles:
        from src.ui.executive.layout import executive_sidebar
        from src.auth.ui import _logout
        from src.database.read_session import read_session
        from src.ui.executive.page_runtime import loading_frame
        from src.ui.executive.motion import load_motion
        executive_titles={page.title for page in pages['Pimpinan']}
        if navigation.title in executive_titles:
            load_motion(navigation.title,navigation.url_path)
            with read_session(),loading_frame(navigation.title,navigation.url_path):
                executive_sidebar(principal, _logout,active_title=navigation.title)
                navigation.run()
            return
    if 'admin' in principal.roles:
        from src.ui.admin.layout import admin_sidebar
        from src.auth.ui import _logout
        admin_sidebar(principal,_logout,active_title=navigation.title)
    navigation.run()

if __name__ == "__main__":
    main()
