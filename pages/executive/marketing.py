from src.ui.shared.assets import asset_text
import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_marketing_analysis
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import FILTER_KEYS, modern_shell_css, dimension_filter
from src.ui.shared.header import page_header
from src.services.marketing_groups import UNKNOWN_MARKETING
from src.ui.executive.marketing import reset_marketing,render_marketing

page_guard('executive')
with st.container(key='executive_home'),st.container(key='executive_marketing_page'),st.container(key='marketing_redesign'),st.container(key='marketing_stage6'):
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/marketing.css')+'</style>')
    result=protected_action(read_marketing_analysis,marketing_id=st.session_state.get(FILTER_KEYS[0]),sector_id=st.session_state.get(FILTER_KEYS[1]))
    page_header('Portofolio Marketing',publication=result['publication'],show_position=True)
    if result['publication'] is None:
        st.info('Belum ada publikasi aktif. Portofolio marketing tersedia setelah data diterbitkan administrator.')
    else:
        with st.container(key='executive_filters',border=True):
            marketing,sector,reset=st.columns([1,1,1],vertical_alignment='center')
            with marketing:dimension_filter('Marketing',[dict(x,label=(x['label'] or '').strip() or UNKNOWN_MARKETING) for x in result['context']['marketing']],FILTER_KEYS[0])
            with sector:dimension_filter('Sektor',result['context']['sectors'],FILTER_KEYS[1])
            with reset:st.button('Reset filter',on_click=reset_marketing,icon=':material/restart_alt:')
        render_marketing(result)
