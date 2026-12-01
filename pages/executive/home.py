import streamlit as st
from src.auth.actions import read_executive_kpis
from src.auth.ui import page_guard,protected_action
from src.ui.executive.layout import SUMMARY_FILTERS,filter_args,filters
from src.ui.executive.portfolio_summary import load_styles,kpi_html,charts_html,focus
from src.ui.shared.header import page_header

page_guard('executive')
load_styles()
with st.container(key='executive_home'),st.container(key='home_redesign',gap=None),st.container(key='portfolio_summary',gap=None):
    header_slot = st.container(key='home_page_header', gap=None)
    condition, history = st.tabs(['Kondisi Portofolio', 'Riwayat & Tren'], key='bagian',
                                 on_change='rerun', bind='query-params')
    if history.open:
        with history:
            from src.ui.executive.history_trends import render_history_tab
            render_history_tab(header_container=header_slot)
    if condition.open:
        with condition:
            result=protected_action(read_executive_kpis,include_context=True, **filter_args(SUMMARY_FILTERS))
            with header_slot:
                page_header('Ringkasan Portofolio',publication=result['publication'],show_position=True)
            if result['publication'] is None:
                st.info('Belum ada publikasi aktif. Ringkasan tersedia setelah data diterbitkan administrator.')
                st.html(kpi_html(result))
            else:
                filters(result['context'], SUMMARY_FILTERS)
                reasons={'empty_selection':'Tidak ada kontrak pada kombinasi filter ini. Ubah pilihan atau reset filter.',
                         'zero_outstanding':'NPF tidak tersedia karena total sisa pokok nol.',
                         'unknown_collectibility':'NPF belum lengkap: terdapat kategori kolektibilitas tidak dikenali; kategori tersebut tetap masuk total sisa pokok.'}
                if result['npf_reason'] in reasons:st.info(reasons[result['npf_reason']])
                st.html(kpi_html(result))
                st.html(charts_html(result))
                focus(result)
