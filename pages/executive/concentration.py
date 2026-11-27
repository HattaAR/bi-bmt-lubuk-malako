from src.ui.shared.assets import asset_text
import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_concentration_analysis
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import FILTER_KEYS, modern_shell_css
from src.ui.shared.header import page_header
from src.ui.executive.concentration_analysis import controls,render

page_guard('executive')
with st.container(key='executive_home'),st.container(key='executive_concentration'),st.container(key='concentration_redesign'),st.container(key='concentration_analysis'):
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/concentration_analysis.css')+'</style>')
    result=protected_action(read_concentration_analysis,marketing_id=st.session_state.get(FILTER_KEYS[0]),
        sector_id=st.session_state.get(FILTER_KEYS[1]))
    page_header('Konsentrasi Portofolio',publication=result['publication'],show_position=True)
    if result['publication'] is None:
        st.info('Belum ada publikasi aktif. Konsentrasi tersedia setelah data diterbitkan administrator.')
    else:
        controls(result['context'])
        render(result)
