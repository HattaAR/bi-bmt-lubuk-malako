"""Admin components following the paired referensi desain UI, with native actions."""
from html import escape
import json
from urllib.parse import quote
import streamlit as st
import pymysql
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number, rupiah
from src.ui.shared.assets import asset_text,asset_uri
from src.ui.shared.design import font_face_css, workspace_css

WARNING_IMPACT={
 'POSITION_DATE_UNKNOWN':'Tanggal posisi belum dikonfirmasi. BI statis tetap dapat digunakan, namun halaman Jatuh Tempo Pembiayaan dan tren posisi belum tersedia. Konfirmasi tanggal posisi di Tahap 1 apabila sudah diketahui resmi dari BMT.',
 'MATURITY_BEFORE_REALIZATION':'Tanggal jatuh tempo lebih awal daripada tanggal realisasi sehingga tidak masuk akal secara kontrak. Nominal kontrak tetap dipertahankan, namun tanggal jatuh tempo dan durasi analitik disimpan NULL. Periksa atau perbaiki tanggal di sumber BMT bila diperlukan.',
 'DATE_INVALID':'Format tanggal tidak dapat dibaca atau kosong. Nominal kontrak tetap dipertahankan, namun tanggal analitik disimpan NULL sehingga tidak masuk hitungan jatuh tempo/durasi. Periksa format tanggal pada berkas sumber bila diperlukan.',
 'GROUP_UNMAPPED':'Kode marketing/sektor belum ada di kamus referensi. Kontrak tetap disimpan dan dikelompokkan sebagai Belum terpetakan agar total portofolio tidak berubah. Perbarui berkas kamus SQLRESULT1 bila ada kode baru.',
 'COLLECTIBILITY_UNKNOWN':'Kode kolektibilitas di luar L/KL/D/M. Kategori tidak dianggap Lancar sehingga rasio NPF belum dapat dinyatakan lengkap. Periksa dan perbaiki kode kolektibilitas pada berkas sumber.',
 'OPTIONAL_NUMBER_INVALID':'Atribut opsional (sisa margin/margin/tenor) kosong atau bukan angka valid. Nilai disimpan NULL sehingga tidak memengaruhi total pokok, namun dikecualikan pada analisis atribut tersebut. Periksa nilai sumber bila atribut ini diperlukan.',
 'INSTALLMENT_PRINCIPAL_INVALID':'Angsuran pokok sumber negatif atau bukan angka valid. Nilai disimpan NULL dan ditampilkan tidak tersedia pada Detail Pembiayaan tanpa mengubah total portofolio. Periksa kolom angsuran_pokok di berkas sumber bila diperlukan.',
 'INSTALLMENT_SEQUENCE_UNVERIFIED':'Kolom angsuranke pada sumber memuat anomali dan belum terverifikasi sebagai urutan angsuran resmi. Kolom ini tidak dipakai untuk indikator dashboard. Tidak diperlukan tindakan khusus dari admin.',
 'MARGIN_ARREARS_ALL_ZERO':'Seluruh nilai tunggakan_basil bernilai nol pada ekspor sumber. Nilai nol bukan bukti tidak ada tunggakan margin sehingga tidak ditampilkan sebagai indikator. Tidak diperlukan tindakan khusus dari admin.',
 'REFERENCE_VALUE_INVALID':'Terdapat baris pasangan kode/nama pada kamus referensi yang kosong atau bukan teks. Baris tersebut dilewati saat membangun kamus agar pemetaan tidak rusak. Rapikan baris kosong/invalid pada sheet SQLRESULT1 bila diperlukan.',
 'historical_missing_or_invalid_date':'Tanggal realisasi, jatuh tempo, atau penyelesaian kosong/tidak valid. Record disimpan pada lineage namun dikecualikan otomatis dari rasio keterlambatan dan durasi. Periksa kelengkapan tanggal pada berkas sumber bila diperlukan.',
 'historical_maturity_before_realization':'Tanggal jatuh tempo lebih awal daripada tanggal realisasi. Record disimpan pada lineage namun dikecualikan otomatis dari analisis durasi dan keterlambatan. Periksa tanggal pada berkas sumber bila diperlukan.',
 'historical_completion_before_realization':'Tanggal penyelesaian lebih awal daripada tanggal realisasi. Record disimpan pada lineage namun dikecualikan otomatis dari analisis durasi dan keterlambatan. Periksa tanggal pada berkas sumber bila diperlukan.',
 'historical_invalid_nominal':'Nominal awal (jml_pinjaman) kosong atau tidak valid. Nilai disimpan NULL sehingga record dikecualikan saat filter Kelompok Nominal aktif. Perbaiki nominal pada sumber bila ingin ikut terkelompok.',
 'historical_potential_exact_duplicate':'Terdapat baris dengan seluruh kolom bernilai identik tanpa ID kontrak unik. Seluruh baris tetap dipertahankan tanpa penghapusan otomatis. Konfirmasi ke BMT lalu centang kotak konfirmasi baris identik sebelum menerbitkan.',
 'historical_identical_values_distinct_records':'Baris identik telah dikonfirmasi BMT sebagai pembiayaan terpisah. Seluruh record dan lineage dipertahankan utuh. Lanjutkan ke pemuatan atau publikasi.',
}


def format_finding_text(f):
    msg=(f.message or '').strip()
    if msg.startswith('{'):
        try:
            payload=json.loads(msg)
        except (ValueError,TypeError):
            payload=None
        if isinstance(payload,dict):
            raw_obj=payload.get('raw')
            raw_val=raw_obj.get('value') if isinstance(raw_obj,dict) else None
            prefix=''
            if f.source_row_number:
                val_text='kosong' if raw_val in (None,'') else f"'{str(raw_val)[:40]}'"
                prefix=f"Baris Excel {f.source_row_number} ({f.field_name or 'kolom'} = {val_text}): "
            return prefix+WARNING_IMPACT.get(f.rule_code,payload.get('reason') or 'Atribut tidak valid dan disimpan NULL.')
    if f.severity=='blocking':
        return msg or 'Pemeriksaan menemukan masalah penghambat pada berkas atau metadata. Perbaiki sumber lalu jalankan pemeriksaan ulang.'
    if f.rule_code.startswith('historical_') and msg and not msg.startswith('Nilai sumber dipertahankan'):
        return msg
    if f.rule_code in WARNING_IMPACT:
        return WARNING_IMPACT[f.rule_code]
    return msg or 'Catatan pemeriksaan.'


def icon(kind):
    paths={'file':'M14 2H6v20h12V6zM14 2v5h5M9 12h6m-6 4h6',
           'tune':'M4 6h16M4 12h16M4 18h16M8 3v6m8 0v6m-8 0v6',
           'check':'M20 6 9 17l-5-5','sync':'M4 7h16m-4-4 4 4-4 4M20 17H4m4-4-4 4 4 4',
           'upload':'M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6'}
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#166547" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{paths.get(kind,paths["file"])}"/></svg>'
    return '<img alt="" aria-hidden="true" width="22" height="22" src="data:image/svg+xml,'+quote(svg,safe='')+'">'


def load_styles():st.html('<style>'+font_face_css()+workspace_css()+asset_text(ROOT/'assets/css/admin.css')+'</style>')


def admin_sidebar(principal,on_logout,active_title):
    load_styles()
    with st.sidebar,st.container(key='admin_shell',gap=None):
        logo=asset_uri(ROOT/'assets/logo-sm.png','image/png')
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
            with left:st.html(f'<div class="adm-profile"><span>{escape(principal.display_name[:2].upper())}</span><div><strong>{escape(principal.display_name)}</strong><small>BMT Lubuk Malako</small></div></div>')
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


def action_hint(text,*,tone='warning'):
    cls='adm-action-hint '+tone if tone in ('blocking','muted') else 'adm-action-hint'
    st.html('<p class="'+cls+'" role="status">'+escape(text)+'</p>')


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
                ('Struktur dan kolom wajib','Sheet historis memuat kolom wajib tgl_realisasi, tgl_jatuh_tempo, dan tgl_akhir_trans.'),
                ('Kelayakan tanggal analitik','Tersedia catatan dengan urutan tanggal valid untuk evaluasi keterlambatan dan durasi akad.'),
                ('Lineage & proteksi immutability','Seluruh baris sumber disimpan utuh tanpa penghapusan otomatis.'),
            ]
        else:
            passed=[
                ('Struktur dan kolom wajib','Seluruh 9 kolom wajib sumber aktif tersedia dan terpetakan.'),
                ('Format nominal inti','Nominal awal, outstanding, dan tunggakan pokok valid pada presisi Decimal.'),
                ('Identitas & keunikan rekening','Pengenal teks dipertahankan; tidak ada rekening berulang setelah normalisasi.'),
            ]
        for title,text in passed:
            rows.append('<tr><td><strong>'+title+'</strong></td><td><span class="adm-status">Lulus</span></td><td>'+text+'</td></tr>')
    labels={'POSITION_DATE_UNKNOWN':'Tanggal posisi laporan','MATURITY_BEFORE_REALIZATION':'Urutan tanggal kontrak',
            'DATE_INVALID':'Format tanggal','GROUP_UNMAPPED':'Pemetaan marketing/sektor','COLLECTIBILITY_UNKNOWN':'Kategori kolektibilitas',
            'OPTIONAL_NUMBER_INVALID':'Atribut nominal/tenor opsional','INSTALLMENT_PRINCIPAL_INVALID':'Angsuran pokok sumber',
            'INSTALLMENT_SEQUENCE_UNVERIFIED':'Urutan angsuran sumber',
            'MARGIN_ARREARS_ALL_ZERO':'Tunggakan margin','ACCOUNT_DUPLICATE':'Keunikan rekening','ACCOUNT_INVALID':'Format rekening',
            'CORE_MONEY_INVALID':'Nominal inti tidak valid','INPUT_INVALID':'Struktur atau format berkas Excel',
            'ACTIVE_EMPTY':'Data pembiayaan aktif kosong','REFERENCE_CODE_CONFLICT':'Konflik kode pada kamus referensi',
            'REFERENCE_LENGTH':'Panjang kode/nama kamus','GROUP_CODE_LENGTH':'Panjang kode kelompok',
            'COLLECTIBILITY_LENGTH':'Panjang kode kolektibilitas',
            'ACTIVE_SHEET_FALLBACK':'Toleransi nama sheet aktif','HISTORICAL_SHEET_FALLBACK':'Toleransi nama sheet historis',
            'REFERENCE_DICTIONARY_FALLBACK_DB':'Kamus referensi (fallback database)',
            'REFERENCE_DICTIONARY_UNAVAILABLE':'Kamus referensi belum tersedia',
            'OPTIONAL_COLUMN_MISSING':'Kolom opsional tidak tersedia',
            'REQUIRED_COLUMN_MISSING':'Kolom wajib tidak ditemukan',
            'DUPLICATE_CURRENT_PUBLICATION':'Duplikasi data (sedang tayang)',
            'DUPLICATE_HISTORICAL_PUBLICATION':'Duplikasi data (riwayat publikasi)',
            'METADATA_REPORT_NAME_INVALID':'Nama laporan pengenal',
            'METADATA_SCOPE_INVALID':'Cakupan laporan',
            'POSITION_DATE_INVALID':'Tanggal posisi laporan',
            'FUTURE_POSITION_DATE':'Tanggal posisi melebihi hari ini',
            'EXPORT_DATE_INVALID':'Tanggal lengkap ekspor',
            'FUTURE_EXPORT_DATE':'Waktu ekspor melebihi hari ini',
            'EXPORT_PERIOD_INCOMPLETE':'Periode ekspor belum lengkap',
            'EXPORT_PERIOD_INVALID':'Periode ekspor tidak valid',
            'EXPORT_PERIOD_MISSING':'Waktu ekspor belum diisi',
            'EXPORT_DATE_MISMATCH':'Bulan/Tahun vs. Tanggal Ekspor tidak cocok',
            'POSITION_AFTER_EXPORT':'Tanggal posisi melebihi waktu ekspor',
            'ACTIVE_FUTURE_REALIZATION_DATE':'Tanggal realisasi aktif di masa depan',
            'ACTIVE_REALIZATION_AFTER_POSITION':'Tanggal realisasi melebihi tanggal posisi',
            'HISTORICAL_FUTURE_REALIZATION_DATE':'Tanggal realisasi historis di masa depan',
            'HISTORICAL_FUTURE_COMPLETION_DATE':'Tanggal selesai historis di masa depan',
            'HISTORICAL_EARLY_PAYOFF_FUTURE_MATURITY':'Pelunasan dipercepat (jatuh tempo masa depan)',
            'HISTORICAL_EMPTY_ROWS':'Baris data historis kosong','HISTORICAL_NO_ELIGIBLE_DATES':'Kelayakan tanggal historis',
            'historical_missing_or_invalid_date':'Tanggal historis tidak lengkap/valid',
            'historical_maturity_before_realization':'Jatuh tempo sebelum realisasi',
            'historical_completion_before_realization':'Penyelesaian sebelum realisasi',
            'historical_invalid_nominal':'Nominal awal historis tidak valid',
            'historical_potential_exact_duplicate':'Baris identik (menunggu konfirmasi BMT)',
            'historical_identical_values_distinct_records':'Baris identik (dikonfirmasi BMT)'}
    blocking_n=sum(1 for f in findings if f.severity=='blocking')
    warning_n=sum(1 for f in findings if f.severity=='warning')
    info_n=sum(1 for f in findings if f.severity=='information')
    pills=[]
    if blocking_n:
        pills.append(f'<span class="adm-pill blocking">● {number(blocking_n)} Penghambat</span>')
    elif validated:
        pills.append('<span class="adm-pill good">✓ 0 Penghambat (wajib lulus)</span>')
    if warning_n:
        pills.append(f'<span class="adm-pill warning">● {number(warning_n)} Perlu ditinjau</span>')
    if info_n:
        pills.append(f'<span class="adm-pill information">● {number(info_n)} Informasi</span>')
    summary_bar=('<div class="adm-summary-pills" aria-label="Ringkasan status temuan">'+''.join(pills)+'</div>') if pills else ''
    shown=findings[:100]
    for f in shown:
        status='Penghambat' if f.severity=='blocking' else 'Perlu ditinjau' if f.severity=='warning' else 'Informasi'
        text=format_finding_text(f)
        source=(f'Baris Excel {f.source_row_number} · ' if f.source_row_number else '')+(f.field_name or 'Laporan')
        rows.append(f'<tr><td><strong title="{escape(f.rule_code)}">{escape(labels.get(f.rule_code,f.rule_code))}</strong><small>{escape(source)}</small></td><td><span class="adm-status {f.severity}">{status}</span></td><td class="adm-finding-msg">{escape(text)}</td></tr>')
    st.html(summary_bar+'<div class="adm-table-scroll"><table class="adm-table adm-findings-table"><thead><tr><th>Pemeriksaan</th><th>Status</th><th>Temuan & dampak penggunaan</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')
    if len(findings)>len(shown):
        st.caption(f'Menampilkan {number(len(shown))} dari {number(len(findings))} temuan rinci; seluruh temuan tetap dicatat saat pemuatan kandidat.')


def column_mapping_table(mapping,*,dataset_kind='active'):
    from src.etl.validate_active import (
        ACTIVE_OPTIONAL_SPECS,ACTIVE_REQUIRED_SPECS,
        HISTORICAL_OPTIONAL_SPECS,HISTORICAL_REQUIRED_SPECS,
    )
    if not mapping or not mapping.get('rows'):
        req_specs,opt_specs=(
            (HISTORICAL_REQUIRED_SPECS,HISTORICAL_OPTIONAL_SPECS)
            if dataset_kind=='historical'
            else (ACTIVE_REQUIRED_SPECS,ACTIVE_OPTIONAL_SPECS)
        )
        req_list=', '.join(col for col,_,_ in req_specs)
        opt_list=', '.join(col for col,_,_ in opt_specs)
        st.caption(f'Kolom wajib inti: {req_list}. Kolom opsional analitik: {opt_list}. Kolom non-analitik/privasi diabaikan otomatis.')
        return
    status_meta={
        'mapped':('Terpetakan',''),
        'optional_missing':('Opsional Tidak Tersedia (fallback)','warning'),
        'required_missing':('Wajib Tidak Ditemukan','blocking'),
    }
    body=[]
    counts={'mapped':0,'optional_missing':0,'required_missing':0}
    for item in mapping['rows']:
        st_key=item['status']
        counts[st_key]=counts.get(st_key,0)+1
        label,cls=status_meta.get(st_key,('Terpetakan',''))
        tier='Wajib inti' if item['tier']=='required' else 'Opsional analitik'
        src_header=item['source_header'] or '—'
        body.append(
            '<tr>'
            f'<td><strong>{escape(item["canonical"])}</strong><small>{escape(item["system_field"])}</small></td>'
            f'<td>{escape(tier)}</td>'
            f'<td>{escape(src_header)}</td>'
            f'<td><span class="adm-status {cls}">{escape(label)}</span></td>'
            f'<td>{escape(item["note"])}</td>'
            '</tr>'
        )
    st.html(
        '<div class="adm-table-scroll"><table class="adm-table">'
        '<thead><tr><th>Kolom & Field Sistem</th><th>Kategori</th><th>Header Berkas</th><th>Status</th><th>Keterangan</th></tr></thead>'
        '<tbody>'+''.join(body)+'</tbody></table></div>'
    )
    ignored=mapping.get('ignored_count',0)
    st.caption(
        f"Terpetakan: {number(counts['mapped'])} · Opsional fallback (NULL): {number(counts['optional_missing'])} · "
        f"Wajib tidak ditemukan: {number(counts['required_missing'])} · "
        f"Kolom non-analitik/privasi diabaikan otomatis: {number(ignored)} kolom."
    )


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
