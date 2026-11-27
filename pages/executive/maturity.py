import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_maturity
from src.ui.executive.layout import FILTER_KEYS,filters
from src.ui.executive.maturity import load_styles,kpis_html,charts_html,coverage,open_monitoring
from src.services.maturity import RANGES
from src.ui.shared.header import page_header
from src.ui.shared.paths import ROOT

page_guard('executive')
load_styles()
with st.container(key='executive_home'),st.container(key='executive_maturity',gap=None):
    result=protected_action(read_maturity,marketing_id=st.session_state.get(FILTER_KEYS[0]),sector_id=st.session_state.get(FILTER_KEYS[1]))
    page_header('Jatuh Tempo Pembiayaan',publication=result['publication'],show_position=True)
    if result['publication'] is None:
        st.info('Belum ada publikasi aktif. Analisis jatuh tempo belum tersedia.')
    else:
        filters(result['context'])
        if result['status']=='position_unconfirmed':
            st.info('Analisis jatuh tempo belum dapat dihitung: tanggal posisi laporan belum dikonfirmasi. Tanggal hari ini, unggah, ekspor, dan publikasi tidak digunakan sebagai pengganti.')
            st.html(kpis_html(result))
            st.page_link(ROOT/'pages/executive/home.py',label='Lihat Ringkasan Portofolio')
        else:
            if result['status']=='empty_selection':st.info('Tidak ada record pada kombinasi filter ini. Ubah pilihan atau reset filter.')
            elif result['status']=='no_eligible_records':st.info('Tidak ada kontrak dengan sisa pokok positif dan tanggal layak dianalisis dalam cakupan ini.')
            st.html(kpis_html(result));st.html(charts_html(result));coverage(result)
            with st.container(key='maturity_drilldown',border=True):
                st.subheader('Pilih kelompok untuk diperiksa')
                groups=result['groups']+result['aging']
                options={g['key']:RANGES[g['key']][0]+' · '+str(g['contracts'])+' kontrak' for g in groups}
                key=st.selectbox('Kelompok jatuh tempo',list(options),format_func=options.get,key='maturity_selected_group')
                selected=next(g for g in groups if g['key']==key)
                st.button('Lihat kelompok di Pemantauan',key='maturity_open_monitoring',type='primary',
                    disabled=selected['contracts']==0,on_click=open_monitoring,args=(result,))
