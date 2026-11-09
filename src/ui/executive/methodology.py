"""Compact leader-facing methodology, separate from unverified model integration."""
from html import escape
import streamlit as st
from src.services.methodology import (ALGORITHMS,METRICS,EVALUATIONS,ANALYSES,
    evaluation_rows,inspect_evidence,filter_definitions,public_documentation)
from src.auth.ui import protected_action
from src.auth.actions import read_history_trends
from src.ui.shared.assets import asset_text
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import modern_shell_css
from src.ui.executive.history_trends import position_text,export_text
from src.ui.executive.motion import scope_attributes

TABS=(':material/verified_user: Penggunaan Skor',':material/analytics: Evaluasi Model',':material/dataset: Data & Definisi')


def table(headers,rows,*,label,cls=''):
    body=''.join('<tr>'+''.join('<td>'+value+'</td>' for value in row)+'</tr>' for row in rows)
    return '<div class="mm-table-scroll '+cls+'" role="region" tabindex="0" aria-label="'+escape(label)+'"><table><thead><tr>'+''.join('<th scope="col">'+escape(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+body+'</tbody></table></div>'


def usage_html():
    rows=[[escape(value) for value in row] for row in ANALYSES]
    return ('<h2>Panduan membaca dashboard</h2><p class="mm-muted">Mulai dari kondisi pembiayaan tercatat; pilih analisis sesuai pertanyaan yang ingin dijawab.</p>'+
            table(('Analisis','Informasi yang Dibaca','Batas Penggunaan'),rows,label='Fungsi setiap analisis',cls='mm-guide-table')+
            '<ol class="mm-steps"><li><b>1</b><span>Pastikan sumber dan cakupan filter</span></li><li><b>2</b><span>Tinjau nominal serta kolektibilitas</span></li><li><b>3</b><span>Konfirmasikan kondisi sebelum tindak lanjut</span></li></ol>')


def metadata_html(evidence):
    if evidence['status']=='verified':
        operation='aktif hanya pada detail pembiayaan dalam konfigurasi ini' if evidence['scoring_enabled'] else 'nonaktif pada konfigurasi ini'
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


def metrics_html(evidence,mode):
    rows=[[escape(row['algorithm']),*['<span class="mm-missing" title="Hasil belum terverifikasi">—</span>' if row[key] is None else f'<span title="{row[key]:.16g}">{row[key]:.4f}</span>' for key in METRICS]] for row in evaluation_rows(evidence,mode)]
    return table(('Algoritma','Accuracy','Precision','Recall','F1-score','ROC-AUC'),rows,label='Hasil evaluasi '+mode,cls='mm-evaluation-table')


def configuration_html(evidence=None):
    if evidence and evidence['status']=='verified':
        return table(('Model','Fitur','Tuning','Parameter'),[['LightGBM','6','F1 kelas 1, CV stratified 5-fold',
            'class_weight=balanced; learning_rate=0,05; max_depth=7; n_estimators=50; num_leaves=15']],label='Konfigurasi LightGBM terverifikasi')
    rows=[[escape(name),*['<span class="mm-missing">—</span>']*4] for name in ALGORITHMS]
    return table(('Algoritma','Paket Fitur','Sasaran Tuning','Threshold','Parameter'),rows,label='Konfigurasi belum terverifikasi')


def sources_html(current_report):
    actual=' / '.join(s['filename']+' · '+s['sheet'] for s in current_report['sources']) if current_report else ''
    active=actual or ('Sumber aktif belum tercatat' if current_report else '1.XLS (sumber aktif yang ditetapkan)')
    note='Mengikuti publikasi aktif; tanggal posisi: '+position_text(current_report) if current_report else 'Belum ada publikasi aktif. Kandidat ready bukan pengganti.'
    rows=[[escape(active),'Pembiayaan aktif','KPI dan pemantauan',escape(note)],
          ['SQLRESULT.XLS','Record pembiayaan selesai','Analisis historis dan sumber penelitian','Publikasi terpisah; bukan data aktif atau bukti model terlatih.'],
          ['SQLRESULT1.XLS','Kamus marketing/sektor','Pemetaan kode ke deskripsi','Join kode many-to-one; baris kontrak tidak digabung dengan sumber aktif.']]
    return table(('Sumber','Isi','Penggunaan','Catatan'),rows,label='Sumber data dan perannya',cls='mm-source-table')


def definitions_html(rows):
    return table(('Indikator','Pengertian / Perhitungan','Cakupan dan Batas'),[[escape(v) for v in row] for row in rows],label='Definisi indikator',cls='mm-definition-table')


def section_html(context,section,html,*,detail=False):
    attributes=scope_attributes(dict(context,metric=section),'Model & Metodologi')+' data-bmt-motion="methodology"'
    marker='data-bmt-methodology-detail' if detail else 'data-bmt-methodology-enter'
    return '<section class="mm-section mm-'+section+'" '+attributes+' '+marker+'>'+html+'</section>'


def render():
    with st.container(key='executive_home'),st.container(key='executive_methodology_page'),st.container(key='methodology_redesign'):
        st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/methodology.css')+'</style>')
        with st.container(key='methodology_header'):
            title,download=st.columns([4,1],vertical_alignment='center')
            with title:st.html('<header class="bmt-page-header"><div><div class="bmt-breadcrumb">Pimpinan / Model &amp; Metodologi</div><h1>Model &amp; Metodologi</h1><p>Panduan membaca analisis, memahami data, dan mengenali batas penggunaannya.</p></div></header>')
            with download:st.download_button('Dokumentasi Model',public_documentation(),file_name='model-metodologi.md',mime='text/markdown',icon=':material/description:')
        context=protected_action(read_history_trends);current=context['current']
        report=next((r for r in context['reports'] if current and r['publication_id']==current['publication_id']),None)
        evidence=inspect_evidence()
        position=position_text(report) if report else 'Belum ada publikasi aktif'
        st.html('<div class="mm-summary"><span>Dasar pembacaan: <strong>publikasi dan filter yang sama</strong></span><span>Tanggal posisi: <strong>'+escape(position)+'</strong></span><span>Ekspor: <strong>'+escape(export_text(report) if report else 'Belum tercatat')+'</strong></span></div>')
        use,evaluate,data=st.tabs(TABS,key='methodology_tabs',on_change='rerun')
        if use.open:
            with use,st.container(key='methodology_usage_content'):
                with st.container(key='methodology_usage',border=True):st.html(section_html(context,'guide',usage_html()))
                with st.container(key='methodology_links',horizontal=True):
                    for path,label in [('quality','Kualitas Portofolio'),('monitoring','Pemantauan & Prioritas'),('simulation','Simulasi Jadwal')]:
                        st.page_link(ROOT/f'pages/executive/{path}.py',label=label,icon=':material/arrow_forward:')
                with st.container(key='methodology_status',border=True):
                    st.html(metadata_html(evidence))
                    with st.expander('Fitur, preprocessing dan sumber bukti',key='methodology_features',on_change='rerun') as features:
                        if features.open:st.html(section_html(context,'features',feature_html(evidence),detail=True))
        if evaluate.open:
            with evaluate,st.container(key='methodology_evaluation_content'):
                with st.container(key='methodology_evaluation',border=True):
                    st.html(section_html(context,'evaluation','<h2>Evaluasi Model Historis</h2><p class="mm-muted">Hasil terverifikasi tersedia untuk LightGBM enam fitur pada data uji; algoritma lain tidak diisi tanpa bukti.</p>'))
                    mode=st.segmented_control('Pilihan Evaluasi',list(EVALUATIONS),default='Data Uji' if evidence['status']=='verified' else 'OOF Training',selection_mode='single',required=True,key='methodology_evaluation_choice')
                    st.html('<p class="mm-mode-help">'+escape(EVALUATIONS[mode])+'</p>'+metrics_html(evidence,mode)+'<p class="mm-note">Tanda — berarti hasil mode tersebut belum tersedia, bukan nol atau peringkat algoritma.</p>')
                    if evidence['status']=='verified':
                        evaluation=evidence['evaluation']
                        st.caption(f'{evaluation["model_records"]:,} record eksperimen · Training {evaluation["train_records"]:,} · Uji {evaluation["test_records"]} · Split acak stratified 80/20, seed {evaluation["seed"]}.')
                        if mode=='Data Uji':
                            matrix=evaluation['confusion_matrix']
                            st.html('<div class="mm-verified-evaluation">'+table(('Aktual → Prediksi','Kelas 0','Kelas 1'),[[f'Kelas {i}',*[str(v) for v in row]] for i,row in enumerate(matrix)],label='Confusion matrix LightGBM data uji')+'</div>')
                            st.caption('kelas 1 = penyelesaian setelah jatuh tempo awal; kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal. Bukan kolektibilitas atau keterlambatan angsuran bulanan. Precision, recall dan F1 untuk kelas 1; ROC-AUC memakai skor kontinu.')
                        st.caption('Sebagian metrik belum mencapai 0,70; belum ada validasi temporal atau kalibrasi. Tenor 300 dikecualikan pada eksperimen, bukan dari data BI. Identitas kontrak/nasabah historis tidak tersedia untuk validasi entitas.')
                with st.container(key='methodology_evaluation_details'):
                    with st.expander('Konfigurasi per algoritma',key='methodology_configuration',on_change='rerun') as configuration:
                        if configuration.open:
                            st.html(section_html(context,'configuration',configuration_html(evidence),detail=True))
                            st.caption('Tidak menetapkan pemenang lima algoritma atau threshold operasional baru. Konfigurasi algoritma tanpa bukti tetap tidak tersedia.')
                    with st.expander('Cara membaca metrik',key='methodology_metrics',on_change='rerun') as metrics:
                        if metrics.open:
                            st.html(section_html(context,'metrics',table(('Metrik','Cara Membaca'),[
                                ['Accuracy','Proporsi seluruh prediksi benar.'],['Precision','Proporsi benar-benar terlambat dari prediksi terlambat.'],
                                ['Recall','Proporsi kontrak terlambat yang terdeteksi.'],['F1-score','Rata-rata harmonik precision dan recall.'],
                                ['ROC-AUC','Kemampuan membedakan kelas memakai skor kontinu; bukan bukti kalibrasi.']],label='Penjelasan metrik'),detail=True))
                            st.caption('Precision, recall dan F1-score merujuk kelas 1 sesuai target proyek; ini definisi, bukan hasil eksperimen.')
                    with st.expander('Prosedur dan keterbatasan',key='methodology_procedures',on_change='rerun') as procedures:
                        if procedures.open:
                            st.write('Eksperimen LightGBM: split acak stratified 80/20, pencarian parameter dengan CV stratified 5-fold dan sasaran F1 kelas 1. Tabel hanya memuat hasil data uji terverifikasi; tidak ada prediksi OOF atau uji temporal yang ditambahkan.')
                            st.write('OOF untuk seleksi berulang bukan evaluasi independen. Data uji yang berulang dipakai mengambil keputusan pengembangan perlu dilaporkan eksploratif. Tidak mencampur metrik terbaik dari eksperimen berbeda.')
                st.html('<p class="mm-note">Halaman ini tidak menjalankan training, tuning, mengubah threshold, atau mengaktifkan skor.</p>')
        if data.open:
            with data,st.container(key='methodology_data_content'):
                with st.container(key='methodology_definitions',border=True):
                    heading,search=st.columns([3,1],vertical_alignment='center')
                    with heading:st.html(section_html(context,'definitions','<h2>Arti Indikator Dashboard</h2><p class="mm-muted">Rumus, penyebut, serta cakupan dan batas pembacaan.</p>'))
                    with search:query=st.text_input('Cari indikator',key='methodology_indicator_search',label_visibility='collapsed',placeholder='Cari indikator…',max_chars=100,icon=':material/search:')
                    definitions=filter_definitions(query)
                    if definitions:st.html(definitions_html(definitions))
                    else:st.info('Tidak ada indikator yang cocok dengan pencarian.')
                with st.container(key='methodology_sources',border=True):
                    st.html('<h2>Data yang Digunakan</h2>'+sources_html(report))
                with st.container(key='methodology_data_notes'):
                    with st.expander('Memahami tanggal laporan',key='methodology_dates',on_change='rerun') as dates:
                        if dates.open:
                            st.html(section_html(context,'dates',table(('Tanggal / Waktu','Makna'),[
                                ['Tanggal posisi',escape(position)+' — kondisi yang direpresentasikan laporan.'],
                                ['Waktu ekspor',escape(export_text(report) if report else 'Belum tercatat')+' — file diambil dari aplikasi BMT.'],
                                ['Waktu unggah','File dimasukkan ke BI.'],['Waktu publikasi','Versi diaktifkan untuk dashboard.']],label='Jenis tanggal dan waktu'),detail=True))
                            st.caption('Posisi unknown tidak diganti tanggal unggah, publikasi, transaksi atau hari ini. Tren dan pengingat berbasis posisi belum tersedia tanpa tanggal/cakupan yang valid.')
                    with st.expander('Bagaimana data diolah?',key='methodology_pipeline',on_change='rerun') as pipeline:
                        if pipeline.open:
                            st.html(section_html(context,'pipeline','<ol class="mm-pipeline"><li>Sumber asli</li><li>Pemetaan dan validasi</li><li>Kandidat dan rekonsiliasi</li><li>Publikasi atomik</li><li>Dashboard</li></ol>',detail=True))
                            st.write('Unggah/validasi tidak otomatis menerbitkan data. Dashboard memakai versi terpublikasi, bukan kandidat siap terbaru. Jika publikasi gagal, sumber sebelumnya dipertahankan.')
                            st.write('Rekening/kode tetap teks. Kamus dipetakan melalui kode many-to-one; kontrak aktif/historis tidak digabung tanpa kunci yang sah. Pembaruan aplikasi sumber tidak otomatis muncul di BI.')
                    with st.expander('Ketentuan membaca hasil',key='methodology_limits',on_change='rerun') as limits:
                        if limits.open:
                            st.write('Tunggakan pokok merupakan bagian outstanding; tidak ditambahkan lagi dan bukan pembilang NPF. Pembilang NPF adalah outstanding KL/D/M. Penyebut marketing adalah outstanding marketing itu; gabungan dihitung dari total nominal, bukan rata-rata rasio.')
                            st.write('Kategori UNKNOWN tidak dianggap Lancar; NPF lengkap tidak tersedia jika kategori belum dikenali atau penyebut nol. NPF <5% bukan bukti BMT sehat/aman. Perlu Ditinjau memakai OR sehingga kontrak yang memenuhi dua kondisi tetap muncul sekali.')
                            st.write('Anomali tanggal tidak menghapus saldo valid dari KPI nominal. Nilai mentah/lineage dan temuan disimpan; tanggal analitik serta input model terkait dapat tidak layak. Tidak memperbaiki tahun atau tenor dengan tebakan.')
                            st.write('Simulasi hanya pokok bulanan. Tanggal input adalah pembayaran pertama; reguler dibulatkan turun ke Rp0,01, sisa dibayar terakhir. Tidak mencakup margin/biaya/penghematan akad lama dan tidak mengubah kontrak, NPF, kolektibilitas atau skor.')
