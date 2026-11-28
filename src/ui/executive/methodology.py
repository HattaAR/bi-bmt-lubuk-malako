"""Compact leader-facing methodology, separate from unverified model integration."""
from html import escape
import streamlit as st
from src.services.methodology import ANALYSES,inspect_evidence,filter_definitions,public_documentation
from src.auth.ui import protected_action
from src.auth.actions import read_history_trends
from src.ui.shared.assets import asset_text
from src.ui.shared.design import scrollable_table
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import modern_shell_css
from src.ui.executive.history_trends import export_text
from src.ui.shared.header import page_header
from src.ui.executive.motion import scope_attributes

TABS=(':material/verified_user: Penggunaan Skor',':material/dataset: Data & Definisi')


def table(headers,rows,*,label,cls=''):
    body=''.join('<tr>'+''.join('<td>'+value+'</td>' for value in row)+'</tr>' for row in rows)
    heading=''.join('<th scope="col">'+escape(h)+'</th>' for h in headers)
    markup='<table><thead><tr>'+heading+'</tr></thead><tbody>'+body+'</tbody></table>'
    return scrollable_table(markup, css_class=f'mm-table-scroll {cls}'.strip(), label=label)


def usage_html():
    rows=[[escape(value) for value in row] for row in ANALYSES]
    return ('<h2>Panduan membaca dashboard</h2>'+
            table(('Analisis','Informasi yang Dibaca','Batas Penggunaan'),rows,label='Fungsi setiap analisis',cls='mm-guide-table')+
            '<ol class="mm-steps"><li><b>1</b><span>Pastikan sumber dan cakupan filter</span></li><li><b>2</b><span>Tinjau nominal serta kolektibilitas</span></li><li><b>3</b><span>Konfirmasikan kondisi sebelum tindak lanjut</span></li></ol>')


def metadata_html(evidence):
    if evidence['status']=='verified':
        operation='tidak ditampilkan pada detail operasional; layanan penelitian dipertahankan'
        return ('<div class="mm-status-row"><div><h2>LightGBM enam fitur</h2><p class="mm-muted">Evaluasi historis terverifikasi. Integrasi operasional '+operation+'.</p></div><span class="mm-status">BI tetap fokus utama</span></div>'
                '<p class="mm-limit">Skor model untuk keterlambatan penyelesaian belum dikalibrasi. Nilainya bukan label kelas atau persentase peluang terlambat yang sudah tervalidasi; tidak menentukan kolektibilitas atau daftar Perlu Ditinjau.</p>')
    status='Berkas ditemukan; belum diverifikasi' if evidence['status']=='unverified' else 'Bukti model belum tersedia'
    return ('<div class="mm-status-row"><div><h2>Model sebagai informasi pendukung</h2><p class="mm-muted">'+status+'. Integrasi skor belum aktif.</p></div><span class="mm-status">BI tetap fokus utama</span></div>'
            '<p class="mm-limit">Skor bukan kepastian keterlambatan, keputusan otomatis, atau probabilitas tervalidasi. Skor kosong bukan risiko rendah.</p>')


def feature_html(evidence):
    if evidence['status']=='verified':
        return table(('Informasi','Status / Penjelasan'),[
            ['Model','LightGBM LGBMClassifier · enam fitur · artefak versi 1'],
            ['Target','kelas 1 = penyelesaian setelah jatuh tempo awal; kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal. Bukan kolektibilitas atau keterlambatan angsuran bulanan.'],
            ['Fitur','Tenor, nominal awal, margin, durasi kontrak, nominal per hari kontrak, hari per unit tenor.'],
            ['Preprocessing','Nominal awal, satuan mentah; tanpa scaling, imputasi atau clipping. Tanggal harus valid.'],
            ['Kelayakan','Di luar rentang training atau revisi tanpa tanggal awal terverifikasi tidak diberi skor. Riwayat revisi unknown tetap keterbatasan.'],
            ['Bukti','Inferensi lokal–Colab 742 kelas sama, selisih skor maksimum 0. Raw langsung Colab delapan contoh; sumber lokal juga dibuktikan selaras melalui hash fitur/label.'],
            ['Kalibrasi dan tanggal pelatihan','Kalibrasi belum tersedia; tanggal ekspor tidak dianggap tanggal pelatihan.']],label='Status bukti model')
    values=(('Target proyek','kelas 1 = penyelesaian setelah jatuh tempo awal; kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal. Bukan kolektibilitas atau keterlambatan angsuran bulanan. Tanggal harus valid.'),
            ('Model terpilih, versi, tanggal pelatihan','Belum dapat diverifikasi.'),
            ('Fitur dan preprocessing','Urutan, satuan, waktu ketersediaan fitur dan transformasi belum terverifikasi.'),
            ('Threshold dan kalibrasi','Belum terverifikasi; skor mentah belum dapat disebut probabilitas.'),
            ('Bukti eksperimen','Berkas kandidat ditemukan, tetapi belum ditelaah atau dimuat.' if evidence['files'] else 'Notebook, artefak dan hasil evaluasi belum ditemukan dalam workspace yang diperiksa.'))
    return table(('Informasi','Status / Penjelasan'),[[escape(v) for v in row] for row in values],label='Status bukti model')


def definitions_html(rows):
    return table(('Indikator','Pengertian / Perhitungan','Cakupan dan Batas'),[[escape(v) for v in row] for row in rows],label='Definisi indikator',cls='mm-definition-table')


def section_html(context,section,html,*,detail=False):
    attributes=scope_attributes(dict(context,metric=section),'Panduan Membaca Dashboard')+' data-bmt-motion="methodology"'
    marker='data-bmt-methodology-detail' if detail else 'data-bmt-methodology-enter'
    return '<section class="mm-section mm-'+section+'" '+attributes+' '+marker+'>'+html+'</section>'


def render():
    with st.container(key='executive_home'),st.container(key='executive_methodology_page'),st.container(key='methodology_redesign'):
        st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/methodology.css')+'</style>')
        context=protected_action(read_history_trends);current=context['current']
        report=next((r for r in context['reports'] if current and r['publication_id']==current['publication_id']),None)
        with st.container(key='methodology_header'):
            title,download=st.columns([4,1],vertical_alignment='center')
            with title:page_header('Panduan Membaca Dashboard',publication=report,show_position=True)
            with download:st.download_button('Dokumentasi Model',public_documentation(),file_name='model-metodologi.md',mime='text/markdown',icon=':material/description:')
        st.html('<div class="mm-summary"><span>Dasar pembacaan: <strong>publikasi dan filter yang sama</strong></span><span>Ekspor: <strong>'+escape(export_text(report) if report else 'Belum tercatat')+'</strong></span></div>')
        if st.session_state.get('methodology_tabs', TABS[0]) not in TABS:
            st.session_state['methodology_tabs'] = TABS[0]
        use,data=st.tabs(TABS,key='methodology_tabs',on_change='rerun')
        if use.open:
            evidence=inspect_evidence()
            with use,st.container(key='methodology_usage_content'):
                with st.container(key='methodology_usage',border=True):st.html(section_html(context,'guide',usage_html()))
                with st.container(key='methodology_links',horizontal=True):
                    for path,label in [('home','Ringkasan Portofolio'),('monitoring','Pemantauan Pembiayaan')]:
                        st.page_link(ROOT/f'pages/executive/{path}.py',label=label,icon=':material/arrow_forward:')
                with st.container(key='methodology_status',border=True):
                    st.html(metadata_html(evidence))
                    with st.expander('Fitur, preprocessing dan sumber bukti',key='methodology_features',on_change='rerun') as features:
                        if features.open:st.html(section_html(context,'features',feature_html(evidence),detail=True))
        if data.open:
            with data,st.container(key='methodology_data_content'):
                with st.container(key='methodology_definitions',border=True):
                    heading,search=st.columns([3,1],vertical_alignment='center')
                    with heading:st.html(section_html(context,'definitions','<h2>Arti Indikator Dashboard</h2>'))
                    with search:query=st.text_input('Cari indikator',key='methodology_indicator_search',label_visibility='collapsed',placeholder='Cari indikator…',max_chars=100,icon=':material/search:')
                    definitions=filter_definitions(query)
                    if definitions:st.html(definitions_html(definitions))
                    else:st.info('Tidak ada indikator yang cocok dengan pencarian.')
