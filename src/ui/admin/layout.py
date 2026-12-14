"""Admin components following the paired referensi desain UI, with native actions."""
from html import escape
from urllib.parse import quote
import streamlit as st
import pymysql
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number, rupiah
from src.ui.shared.assets import asset_text,asset_uri
from src.ui.shared.design import workspace_css

WARNING_IMPACT={
 'POSITION_DATE_UNKNOWN':'BI statis dapat digunakan. Tren posisi dan pengingat berbasis tanggal posisi belum tersedia.',
 'MATURITY_BEFORE_REALIZATION':'Kontrak dan nominal dipertahankan; jatuh tempo analitik/durasi NULL, input model tidak layak.',
 'DATE_INVALID':'Tanggal analitik/durasi tidak valid menjadi NULL; nominal tetap dipertahankan.',
 'GROUP_UNMAPPED':'Kontrak disimpan sebagai belum terpetakan; rincian kelompok perlu ditinjau.',
 'COLLECTIBILITY_UNKNOWN':'Kategori tidak dianggap Lancar. NPF tidak dapat dinyatakan lengkap.',
 'OPTIONAL_NUMBER_INVALID':'Atribut opsional menjadi NULL; tidak digunakan untuk analisis/model terkait.',
 'INSTALLMENT_SEQUENCE_UNVERIFIED':'Urutan angsuran sumber tidak digunakan untuk indikator maupun fitur model.',
 'MARGIN_ARREARS_ALL_ZERO':'Nilai nol bukan bukti tidak ada tunggakan margin; indikator ini tidak digunakan.',
 'REFERENCE_VALUE_INVALID':'Pasangan kode/nama kosong atau bukan teks tidak digunakan dalam kamus.',
 'historical_missing_or_invalid_date':'Record disimpan pada lineage, namun dikecualikan dari rasio keterlambatan dan analisis durasi.',
 'historical_maturity_before_realization':'Jatuh tempo lebih awal dari realisasi; record dikecualikan dari analisis durasi dan keterlambatan.',
 'historical_completion_before_realization':'Tanggal selesai lebih awal dari realisasi; record dikecualikan dari analisis durasi dan keterlambatan.',
 'historical_invalid_nominal':'Nominal tidak valid menjadi NULL; record dikecualikan saat filter kelompok nominal aktif.',
 'historical_potential_exact_duplicate':'Seluruh baris tetap dipertahankan tanpa penghapusan otomatis; perlu konfirmasi eksplisit BMT sebelum publikasi.',
 'historical_identical_values_distinct_records':'Baris identik telah dikonfirmasi sebagai pembiayaan berbeda; seluruh record dan lineage dipertahankan.',
}


def icon(kind):
    paths={'file':'M14 2H6v20h12V6zM14 2v5h5M9 12h6m-6 4h6',
           'tune':'M4 6h16M4 12h16M4 18h16M8 3v6m8 0v6m-8 0v6',
           'check':'M20 6 9 17l-5-5','sync':'M4 7h16m-4-4 4 4-4 4M20 17H4m4-4-4 4 4 4',
           'upload':'M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6'}
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#166547" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{paths.get(kind,paths["file"])}"/></svg>'
    return '<img alt="" aria-hidden="true" width="22" height="22" src="data:image/svg+xml,'+quote(svg,safe='')+'">'


def load_styles():st.html('<style>'+workspace_css()+asset_text(ROOT/'assets/css/admin.css')+'</style>')


def admin_sidebar(principal,on_logout,active_title):
    load_styles()
    with st.sidebar,st.container(key='admin_shell',gap=None):
        logo=asset_uri(ROOT/'assets/logo.png','image/png')
        st.html(f'<div class="adm-brand"><img src="{logo}" width="40" height="40" alt="Logo BMT"><div><strong>BI BMT Lubuk Malako</strong><span>● Admin Sistem BI</span></div></div>')
        st.html('<p class="adm-nav-heading">PENGELOLAAN DATA</p>')
        for file,label,symbol,title in [('admin_upload','Unggah & Validasi Data','upload_file','Unggah & validasi'),('admin_history','Riwayat Unggahan','history','Riwayat unggahan'),('admin_users','Manajemen Pengguna','manage_accounts','Manajemen pengguna')]:
            with st.container(key='admin_nav_'+file,gap=None):
                if title==active_title:
                    with st.container(key='admin_current_nav',gap=None):st.page_link(ROOT/f'pages/admin/{file.removeprefix("admin_")}.py',label=label,icon=f':material/{symbol}:')
                else:st.page_link(ROOT/f'pages/admin/{file.removeprefix("admin_")}.py',label=label,icon=f':material/{symbol}:')
        if 'executive' in principal.roles:st.page_link(ROOT/'pages/executive/home.py',label='Ringkasan Portofolio',icon=':material/dashboard:')
        with st.container(key='admin_account'):
            left,right=st.columns([5,1],gap='small',vertical_alignment='center')
            with left:st.html(f'<div class="adm-profile"><span>{escape(principal.display_name[:2].upper())}</span><div><strong>{escape(principal.display_name)}</strong><small>KSPPS BMT Lubuk Malako</small></div></div>')
            with right:st.button('Keluar',icon=':material/logout:',on_click=on_logout,help='Keluar dari sistem admin',key='admin_logout')


def stepper(stage):
    labels=[('Unggah File','Informasi laporan & berkas Excel'),('Periksa Data','Validasi struktur & anomali'),('Terbitkan','Pembaruan ke dashboard BI')]
    items=[]
    for i,(title,description) in enumerate(labels,1):
        status='active' if i==stage else 'done' if i<stage else 'locked'
        if status=='locked':description='Selesaikan tahap unggah' if i==2 else 'Setelah kandidat dimuat'
        availability=' aria-disabled="true" title="'+escape(description)+'"' if status=='locked' else ''
        items.append(f'<div class="adm-step {status}" '+('aria-current="step"' if i==stage else '')+availability+f'><span class="adm-step-number">{"✓" if i<stage else i}</span><div><strong>Tahap {i}: {title}</strong><small>{escape(description)}</small></div></div>')
    st.html('<section class="adm-stepper" aria-label="Tahapan unggah dan validasi">'+''.join(items)+'</section>')


def section_heading(title,kind='file',description=None,badge=None):
    st.html('<div class="adm-section-title"><div>'+icon(kind)+'<div><h2>'+escape(title)+'</h2>'+
            ('<p>'+escape(description)+'</p>' if description else '')+'</div></div>'+
            ('<span class="adm-badge">'+escape(badge)+'</span>' if badge else '')+'</div>')


def note(text,*,warning=True):
    st.html('<div class="adm-note '+('warning' if warning else '')+'">'+escape(text)+'</div>')


def file_summary(candidate):
    meta=candidate.report_metadata
    entries=[('Nama Laporan',meta['report_name']),('File',candidate.active_source.path.name),
             ('Sheet',candidate.active_source.sheet),('Jenis Dataset','Pembiayaan aktif'),
             ('Baris',number(candidate.summary['rows'])),('Waktu Ekspor',meta['export_date'] or meta['export_period_text'] or 'Belum diketahui'),
             ('Tanggal Posisi',meta['position_date'] or 'Belum diketahui'),('Cakupan Entitas',meta['scope_description'])]
    st.html('<dl class="adm-report-grid">'+''.join('<div><dt>'+escape(k)+'</dt><dd>'+escape(v)+'</dd></div>' for k,v in entries)+'</dl>')


def historical_file_summary(candidate):
    meta=candidate.report_metadata or {}
    summary=candidate.summary
    entries=[('Nama Laporan',meta.get('report_name') or 'Pembiayaan Historis Selesai'),
             ('File',candidate.source.path.name),
             ('Sheet',candidate.source.sheet),
             ('Jenis Dataset','Pembiayaan historis selesai'),
             ('Total Catatan',number(summary['rows'])),
             ('Catatan Layak',number(summary['eligible'])),
             ('Nominal Awal Tercatat',rupiah(summary['original_principal'])),
             ('Catatan / Cakupan',meta.get('scope_description') or '—')]
    st.html('<dl class="adm-report-grid">'+''.join('<div><dt>'+escape(k)+'</dt><dd>'+escape(v)+'</dd></div>' for k,v in entries)+'</dl>')


def findings_table(findings,*,validated=False,dataset_kind='active'):
    rows=[]
    if validated:
        if dataset_kind=='historical':
            passed=[
                ('Struktur dan kolom wajib','Sheet SQLRESULT memuat tgl_realisasi, tgl_jatuh_tempo, tgl_akhir_trans, dan jml_pinjaman.'),
                ('Kelayakan tanggal analitik','Tersedia catatan dengan urutan tanggal valid untuk evaluasi keterlambatan dan durasi akad.'),
                ('Lineage & proteksi immutability','Seluruh baris sumber disimpan utuh tanpa penghapusan otomatis.'),
            ]
        else:
            passed=[
                ('Struktur dan kolom wajib','Seluruh kolom wajib sumber aktif dan kamus tersedia.'),
                ('Format nominal inti','Nominal awal, outstanding, dan tunggakan pokok valid pada presisi Decimal.'),
                ('Identitas & keunikan rekening','Pengenal teks dipertahankan; tidak ada rekening berulang setelah normalisasi.'),
            ]
        for title,text in passed:
            rows.append('<tr><td><strong>'+title+'</strong></td><td><span class="adm-status">Lulus</span></td><td>'+text+'</td></tr>')
    labels={'POSITION_DATE_UNKNOWN':'Tanggal posisi laporan','MATURITY_BEFORE_REALIZATION':'Urutan tanggal kontrak',
            'DATE_INVALID':'Format tanggal','GROUP_UNMAPPED':'Pemetaan marketing/sektor','COLLECTIBILITY_UNKNOWN':'Kategori kolektibilitas',
            'OPTIONAL_NUMBER_INVALID':'Atribut nominal/tenor opsional','INSTALLMENT_SEQUENCE_UNVERIFIED':'Urutan angsuran sumber',
            'MARGIN_ARREARS_ALL_ZERO':'Tunggakan margin','ACCOUNT_DUPLICATE':'Keunikan rekening','ACCOUNT_INVALID':'Format rekening',
            'CORE_MONEY_INVALID':'Nominal inti tidak valid','INPUT_INVALID':'Format, sheet, atau metadata sumber',
            'HISTORICAL_EMPTY_ROWS':'Baris data historis kosong','HISTORICAL_NO_ELIGIBLE_DATES':'Kelayakan tanggal historis',
            'historical_missing_or_invalid_date':'Tanggal historis tidak lengkap/valid',
            'historical_maturity_before_realization':'Jatuh tempo sebelum realisasi',
            'historical_completion_before_realization':'Penyelesaian sebelum realisasi',
            'historical_invalid_nominal':'Nominal awal historis tidak valid',
            'historical_potential_exact_duplicate':'Baris identik (menunggu konfirmasi BMT)',
            'historical_identical_values_distinct_records':'Baris identik (dikonfirmasi BMT)'}
    shown=findings[:100]
    for f in shown:
        status='Penghambat' if f.severity=='blocking' else 'Perlu ditinjau' if f.severity=='warning' else 'Informasi'
        text=WARNING_IMPACT.get(f.rule_code, f.message if f.severity=='blocking' and f.rule_code.startswith('HISTORICAL_') else ('Nilai/struktur tidak memenuhi aturan validasi. Perbaiki sumber dan jalankan pemeriksaan ulang.' if f.severity=='blocking' else f.message))
        source=(f'Baris Excel {f.source_row_number} · ' if f.source_row_number else '')+(f.field_name or 'Laporan')
        rows.append(f'<tr><td><strong title="{escape(f.rule_code)}">{escape(labels.get(f.rule_code,f.rule_code))}</strong><small>{escape(source)}</small></td><td><span class="adm-status {f.severity}">{status}</span></td><td>{escape(text)}</td></tr>')
    st.html('<div class="adm-table-scroll"><table class="adm-table"><thead><tr><th>Pemeriksaan</th><th>Status</th><th>Temuan & dampak penggunaan</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')
    if len(findings)>len(shown):
        st.caption(f'Menampilkan {number(len(shown))} dari {number(len(findings))} temuan rinci; seluruh temuan tetap dicatat saat pemuatan kandidat.')


def preview_table(candidate):
    rows=[]
    for r in candidate.rows[:5]:
        rows.append('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in (f'Baris {r.source_row_number}',candidate.marketing.get(r.marketing_code,'Belum terpetakan'),r.category,rupiah(r.money['saldo_nominatif']),rupiah(r.money['tunggakan_pokok']),r.maturity_date.isoformat() if r.maturity_date else '—'))+'</tr>')
    st.html('<div class="adm-table-scroll"><table class="adm-table"><thead><tr><th>Lineage</th><th>Marketing</th><th>Kolektibilitas</th><th>Outstanding</th><th>Tunggakan</th><th>Jatuh Tempo</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')


def historical_preview_table(candidate):
    rows=[]
    for r in candidate.rows[:10]:
        if not r['eligible']:
            outcome='Dikecualikan'
        elif r['target_late']==1:
            outcome=f"Terlambat (+{number(r['completion_delay_days'])} hari)"
        else:
            outcome='Tepat waktu'
        nominal=rupiah(r['original_principal']) if r['original_principal'] is not None else 'Tidak valid'
        values=(
            f"Baris {r['source_row_number']}",
            r['realization_date'].isoformat() if r['realization_date'] else '—',
            r['original_maturity_date'].isoformat() if r['original_maturity_date'] else '—',
            r['completion_date'].isoformat() if r['completion_date'] else '—',
            nominal,
            'Layak' if r['eligible'] else 'Tidak layak',
            outcome,
        )
        rows.append('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in values)+'</tr>')
    st.html('<div class="adm-table-scroll"><table class="adm-table"><thead><tr><th>Lineage</th><th>Realisasi</th><th>Jatuh Tempo</th><th>Selesai</th><th>Nominal Awal</th><th>Status Tanggal</th><th>Hasil Penyelesaian</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')


def call(action,*args,**kwargs):
    from src.auth.session import AuthenticationRequired,AccessDenied
    from src.auth.service import AuthenticationUnavailable
    from src.database.publication_checks import PublicationError
    from src.database.user_management import UserManagementError
    try:return action(st.session_state,*args,**kwargs)
    except (AuthenticationRequired,AccessDenied,AuthenticationUnavailable):
        st.error('Akses berubah atau sesi berakhir. Masuk kembali melalui halaman utama.')
    except (PublicationError,UserManagementError) as error:st.error(str(error))
    except (pymysql.MySQLError,OSError,ValueError):
        st.error('Operasi belum dapat dikonfirmasi. Periksa ulang sumber atau preview sebelum mencoba kembali.')
    st.stop()


def footer():st.html('<footer class="adm-footer">Sistem Business Intelligence KSPPS BMT Lubuk Malako • Modul Administrasi &amp; Unggah Data</footer>')
