from html import escape
import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import read_history_trends
from src.ui.shared.assets import asset_text
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number
from src.ui.executive.layout import modern_shell_css
from src.ui.executive.history_trends import (REASONS,current_html,reports_html,event_rows,
    detail_html,motion_attributes,report_name,event_time)

principal=page_guard('executive')
with st.container(key='executive_home'),st.container(key='executive_history_trends_page'),st.container(key='history_redesign'):
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/history_trends.css')+'</style>')
    st.html('<header class="bmt-page-header"><div><div class="bmt-breadcrumb">Pimpinan / Riwayat &amp; Tren</div><h1>Riwayat &amp; Tren</h1><p>Telusuri sumber dashboard dan riwayat laporan yang telah diterbitkan.</p></div></header>')
    result=protected_action(read_history_trends);ready=result['readiness'];current=result['current']
    current_report=next((r for r in result['reports'] if current and r['publication_id']==current['publication_id']),None)
    with st.container(key='trend_availability'):
        st.html(current_html(current_report))
    with st.container(key='trend_reports',border=True):
        st.html('<section class="rt-reports-frame" '+motion_attributes(result)+' data-bmt-history-enter><div class="rt-section-heading"><div><h2>Riwayat Laporan Terpublikasi</h2><p>Satu baris per versi pembiayaan aktif; koreksi bukan otomatis periode baru.</p></div><span>'+number(len(result['reports']))+' laporan</span></div>'+reports_html(result['reports'],current)+'</section>')
        with st.expander('Detail metadata laporan',key='trend_report_details',on_change='rerun') as detail:
            if detail.open:
                if result['reports']:
                    by_id={r['publication_id']:r for r in result['reports']}
                    if st.session_state.get('trend_report_selection') not in by_id:st.session_state['trend_report_selection']=next(iter(by_id))
                    chosen=st.selectbox('Laporan terpublikasi',list(by_id),key='trend_report_selection',format_func=lambda value:report_name(by_id[value])+' · '+event_time(by_id[value]['published_at']))
                    st.html('<div class="rt-detail-motion" '+motion_attributes(result,detail=chosen)+' data-bmt-history-detail>'+detail_html(by_id[chosen],current)+'</div>')
                else:st.info('Belum ada metadata laporan terpublikasi yang dapat dibuka.')
    with st.container(key='trend_panel',border=True):
        with st.container(key='trend_empty'):
            st.html('<section class="rt-trend-unavailable"><span class="rt-eyebrow">TREN KONDISI PEMBIAYAAN</span><h2>Perbandingan antarperiode belum tersedia</h2><p>'+escape(REASONS[ready['reason']])+'</p><p class="rt-prerequisite">Diperlukan tanggal posisi berbeda yang terkonfirmasi serta pengesahan cakupan dan definisi sebanding. Mesin perbandingan belum diaktifkan.</p></section>')
            st.page_link(ROOT/'pages/executive/quality.py',label='Lihat Kondisi Saat Ini',icon=':material/arrow_forward:')
    with st.container(key='trend_history_details'):
        with st.expander('Kapan tren dapat ditampilkan?',icon=':material/help:'):
            st.write('Unggahan, publikasi ulang, koreksi, atau file yang sama tidak otomatis membentuk periode baru. Tanggal unggah, publikasi, realisasi, transaksi, dan komputer tidak menggantikan tanggal posisi.')
            st.write('Kesamaan jumlah kontrak atau versi skema belum membuktikan cakupan sebanding. Pengesahan cakupan/definisi dan mesin pembandingan masih merupakan pekerjaan terpisah.')
            st.caption(f"Laporan terpublikasi: {ready['published_reports']}; tanggal posisi berbeda terkonfirmasi: {ready['distinct_confirmed_positions']}; posisi belum terkonfirmasi: {ready['unknown_positions']}.")
        with st.expander('Riwayat pencatatan, unggah, dan publikasi',icon=':material/history:',key='trend_event_history',on_change='rerun') as history:
            if history.open:
                st.caption('Peristiwa administrasi dalam UTC, bukan tren kondisi pembiayaan. Kandidat ready belum menjadi laporan terpublikasi.')
                if result['inventory']:st.dataframe(event_rows(result['inventory']),hide_index=True,width='stretch')
                else:st.info('Belum ada versi pembiayaan aktif yang tercatat.')
