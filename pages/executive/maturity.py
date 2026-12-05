import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_maturity
from src.ui.executive.layout import MATURITY_FILTERS,filter_args,filters
from src.ui.executive.maturity import load_styles,kpis_html,render_charts,coverage,open_monitoring,reset_maturity_selection,sync_from_dropdown
from src.services.maturity import RANGES
from src.ui.shared.header import page_header
from src.ui.shared.paths import ROOT

page_guard('executive')
load_styles()
with st.container(key='executive_home'),st.container(key='executive_maturity',gap=None):
    result=protected_action(read_maturity,**filter_args(MATURITY_FILTERS))
    page_header('Jatuh Tempo Pembiayaan',publication=result['publication'],show_position=True)
    if result['publication'] is None:
        st.info('Belum ada publikasi aktif. Analisis jatuh tempo belum tersedia.')
    else:
        filters(result['context'], MATURITY_FILTERS, on_reset=reset_maturity_selection)
        if result['status']=='position_unconfirmed':
            st.info('Analisis jatuh tempo belum dapat dihitung: tanggal posisi laporan belum dikonfirmasi. Tanggal hari ini, unggah, ekspor, dan publikasi tidak digunakan sebagai pengganti.')
            st.html(kpis_html(result))
            st.page_link(ROOT/'pages/executive/home.py',label='Lihat Ringkasan Portofolio')
        else:
            if result['status']=='empty_selection':st.info('Tidak ada record pada kombinasi filter ini. Ubah pilihan atau reset filter.')
            elif result['status']=='no_eligible_records':st.info('Tidak ada kontrak dengan sisa pokok positif dan tanggal layak dianalisis dalam cakupan ini.')
            st.html(kpis_html(result));render_charts(result);coverage(result)
            with st.container(key='maturity_drilldown',border=True,horizontal=True,vertical_alignment='bottom'):
                groups=result['groups']+result['aging']
                options={g['key']:RANGES[g['key']][0]+' · '+str(g['contracts'])+' kontrak' for g in groups}
                selection_key='maturity_selected_group'
                selection_scope=(result['publication']['publication_id'], result['filters']['marketing_id'], result['filters']['sector_id'])
                if st.session_state.get('maturity_group_scope') != selection_scope:
                    # The group ID can stay valid while its displayed count changes.
                    selected_key=st.session_state.get(selection_key)
                    st.session_state[selection_key]=selected_key if selected_key in options else next(iter(options))
                    st.session_state['maturity_group_scope']=selection_scope
                key=st.selectbox('Kelompok jatuh tempo',list(options),format_func=options.get,key=selection_key,on_change=sync_from_dropdown)
                selected=next(g for g in groups if g['key']==key)
                st.button('Lihat kelompok di Pemantauan',key='maturity_open_monitoring',type='primary',
                    disabled=selected['contracts']==0,on_click=open_monitoring,args=(result,))
