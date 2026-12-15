from src.ui.shared.assets import asset_text
import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_historical
from src.database.historical_analysis import DURATIONS,NOMINALS
from src.ui.shared.paths import ROOT
from src.ui.shared.header import page_header
from src.ui.executive.layout import modern_shell_css
from src.ui.executive.historical import KEYS,reset_historical,analysis_html

page_guard('executive')
with st.container(key='executive_home'),st.container(key='executive_historical_page'),st.container(key='historical_redesign'):
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/historical.css')+'</style>')
    result=protected_action(read_historical,year=st.session_state.get(KEYS[0]),duration=st.session_state.get(KEYS[1]),nominal=st.session_state.get(KEYS[2]))
    page_header('Evaluasi Pembiayaan Selesai')
    st.html('<h2 class="hi-section-title">Pola Penyelesaian Pembiayaan</h2>')
    if result['publication'] is None:
        st.html('<section class="hi-empty"><h3>Data historis belum tersedia</h3><p>Menunggu publikasi historis SQLRESULT.</p></section>')
    else:
        with st.container(key='historical_filters',border=True):
            columns=st.columns(4,vertical_alignment='bottom')
            duration_options=result.get('durations',list(DURATIONS))
            nominal_options=result.get('nominals',list(NOMINALS))
            with columns[0]:
                if st.session_state.get(KEYS[0]) not in [None,*result['years']]:st.session_state[KEYS[0]]=None;st.rerun()
                st.selectbox('Tahun realisasi',[None,*result['years']],key=KEYS[0],placeholder='Semua tahun',format_func=lambda y:'Semua tahun' if y is None else str(y),help='Tahun realisasi kontrak awal, bukan tahun penyelesaian.')
            with columns[1]:
                if st.session_state.get(KEYS[1]) not in [None,*duration_options]:st.session_state[KEYS[1]]=None;st.rerun()
                st.selectbox('Durasi kontrak',[None,*duration_options],placeholder='Semua durasi',format_func=lambda k:DURATIONS.get(k,'Semua durasi'),key=KEYS[1])
            with columns[2]:
                if st.session_state.get(KEYS[2]) not in [None,*nominal_options]:st.session_state[KEYS[2]]=None;st.rerun()
                st.selectbox('Nominal pembiayaan',[None,*nominal_options],placeholder='Semua nominal',format_func=lambda k:NOMINALS.get(k,'Semua nominal'),key=KEYS[2],help='Kelompok nominal belum tersedia karena kolom jml_pinjaman kosong pada publikasi ini.' if not nominal_options else None)
            with columns[3]:st.button('Reset filter',on_click=reset_historical,icon=':material/restart_alt:',width='stretch')
        if result['status']!='available':st.info('Tidak ada record dengan tanggal valid pada cakupan filter ini. Nilai persentase tidak tersedia.')
        st.html(analysis_html(result))
