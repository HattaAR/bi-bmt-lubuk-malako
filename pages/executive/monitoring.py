import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_monitoring
from src.ui.shared.header import page_header
from src.ui.shared.paths import ROOT
from src.ui.executive.monitoring import initialize,request_args,controls,render_scopes,render_segment_profile,render_list,detail_dialog,reset_monitor_filters,load_monitor_styles

page_guard('executive')
initialize()
load_monitor_styles()
with st.container(key='executive_home'),st.container(key='executive_monitoring'),st.container(key='monitor_redesign',gap=None):
    header=st.empty()
    with header.container(gap=None):
        page_header('Pemantauan Pembiayaan')
    with st.spinner('Memuat daftar pembiayaan…',show_time=False):
        result=protected_action(read_monitoring,**request_args())
    with header.container(gap=None):
        page_header('Pemantauan Pembiayaan',publication=result['publication'],show_position=True)
    if result['publication'] is None:
        st.info('Belum ada publikasi aktif. Daftar tersedia setelah data diterbitkan administrator.')
    elif result['status'] in {'stale_scope','position_unconfirmed'}:
        st.info('Tanggal posisi belum dikonfirmasi; cakupan jatuh tempo tidak dapat dihitung. Reset filter atau kembali ke halaman asal.' if result['status']=='position_unconfirmed' else 'Publikasi telah berubah. Pilih ulang cakupan dari halaman asal atau reset filter.')
        st.page_link(ROOT/'pages/executive/home.py',label='Kembali ke Ringkasan Portofolio')
        st.page_link(ROOT/'pages/executive/concentration.py',label='Kembali ke Konsentrasi Portofolio')
        st.page_link(ROOT/'pages/executive/maturity.py',label='Kembali ke Jatuh Tempo Pembiayaan')
        st.button('Reset filter',on_click=reset_monitor_filters)
    else:
        render_scopes()
        render_segment_profile(result)
        controls(result['context'],publication=result['publication'],maturity=result.get('maturity_scope'),concentration=result.get('concentration_scope'))
        if result['status']=='empty_selection':st.info('Tidak ada pembiayaan pada cakupan filter ini. Ubah pilihan atau reset filter.')
        render_list(result)
        if st.session_state['monitor_detail'] is not None:detail_dialog(result)
