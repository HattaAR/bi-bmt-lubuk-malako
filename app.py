import streamlit as st
import os
from pathlib import Path

from src.auth.ui import entry_principal, page_guard

PAGES = Path(__file__).resolve().parent / "pages"

def main():
    st.set_page_config(page_title="BMT Lubuk Malako BI System", layout="wide", initial_sidebar_state="auto")
    if (os.getenv('BI_BMT_DEMO_MODE')=='1' and
            os.getenv('DB_NAME','').startswith('bi_bmt_demo_admin_')):
        st.html('<span role="status" class="bmt-demo-marker" style="position:fixed;top:8px;right:24px;z-index:1002;padding:5px 10px;border:1px solid #99d6cb;border-radius:6px;background:#ecfdf5;color:#14564b;font:600 12px/1.4 sans-serif;pointer-events:none">Data Demo · seluruh data fiktif</span>')
    from src.database.read_session import read_session
    with read_session():
        principal = entry_principal()
        if principal is None:
            return
        from src.ui.shared.routes import ROUTES,ALIASES
        pages = {}
        for role,label in (('admin','Admin'),('executive','Pimpinan')):
            if role in principal.roles:
                pages[label]=[
                    st.Page(PAGES/source,title=title,
                            url_path=None if role=='admin' and index==0 else url,
                            default=index==0 and (role=='admin' or 'admin' not in principal.roles))
                    for index,(source,title,url) in enumerate(ROUTES[role]+ALIASES.get(role,[]))
                ]
        admin_bookmark = None
        if 'admin' in principal.roles:
            upload_source, upload_title, upload_url = ROUTES['admin'][0]

            def open_admin_upload():
                page_guard('admin')
                st.switch_page(PAGES / upload_source)

            # The default page's public path is always root in Streamlit.
            admin_bookmark = st.Page(open_admin_upload, title=upload_title, url_path=upload_url, visibility='hidden')
            pages['Admin'].append(admin_bookmark)
        def denied():
            st.error('Anda tidak memiliki akses ke halaman ini.')
        denied_routes=[st.Page(denied,title=title,url_path=url) for role,group in ROUTES.items()
                       if role not in principal.roles for _,title,url in group+ALIASES.get(role,[])]
        if denied_routes:pages['Akses']=denied_routes
        navigation = st.navigation(pages, position="hidden")
        if navigation is admin_bookmark or navigation.url_path in {url for role,group in ALIASES.items() if role in principal.roles for _,_,url in group}:
            navigation.run()
            return
        if st.session_state.pop('_bmt_login_routing',False):
            allowed=[page for group,pages_for_role in pages.items() if group!='Akses' for page in pages_for_role]
            if navigation not in allowed:
                # A different role must leave the prior user's URL after setup.
                # Refresh/direct access still uses the usual guards; no role bypass.
                st.switch_page(allowed[0])
        if "executive" in principal.roles:
            from src.ui.executive.layout import executive_sidebar, load_styles
            from src.auth.ui import _logout
            from src.ui.executive.page_runtime import loading_frame
            from src.ui.executive.motion import load_motion
            executive_titles={page.title for page in pages['Pimpinan']}
            if navigation.title in executive_titles:
                load_styles()
                prev_route = st.session_state.get('_bmt_last_exec_route')
                if navigation.url_path == 'pemantauan':
                    is_drilldown = st.session_state.pop('_bmt_monitor_drilldown', False)
                    if prev_route is not None and prev_route != 'pemantauan' and not is_drilldown:
                        from src.ui.executive.monitoring import reset_monitor
                        reset_monitor()
                else:
                    st.session_state.pop('_bmt_monitor_drilldown', None)
                st.session_state['_bmt_last_exec_route'] = navigation.url_path
                load_motion(navigation.title,navigation.url_path)
                with loading_frame(
                    navigation.title,navigation.url_path,
                    show_placeholder=navigation.url_path!='pemantauan',
                ):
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
