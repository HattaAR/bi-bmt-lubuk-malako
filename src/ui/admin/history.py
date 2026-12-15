"""Upload history and controlled publication reactivation using the shared admin shell."""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from html import escape
import json
import streamlit as st
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number, rupiah
from src.ui.shared.assets import asset_text
from src.ui.shared.design import scrollable_table
from src.ui.shared.header import page_header
from src.ui.admin import layout as admin
from src.auth.admin_actions import (
    reactivate_admin_publication,
    read_admin_history,
    read_admin_history_detail,
)
from src.auth.ui import page_guard

KINDS={None:'Semua Jenis','active':'Pembiayaan aktif','historical':'Historis selesai','transactions':'Transaksi'}
STATUSES={None:'Semua Status','current':'Digunakan dashboard','previous':'Pernah diterbitkan',
          'published':'Seluruh terbitan','ready':'Siap diterbitkan','invalid':'Perlu perbaikan','draft':'Draft','validating':'Dalam pemeriksaan'}
LABELS={'published':'Diterbitkan','ready':'Siap diterbitkan','invalid':'Perlu perbaikan','draft':'Draft','validating':'Dalam pemeriksaan'}
SORTS={'uploaded_desc':'Unggahan terbaru','uploaded_asc':'Unggahan terlama','name_asc':'Nama laporan A–Z'}
DEFAULTS=dict(ah_search='',ah_kind=None,ah_status=None,ah_sort='uploaded_desc',ah_page=1,ah_size=10,ah_selected=None)
_TABLE=st.components.v2.component('upload_history_table',html='<div class="ah-table-mount"></div>',
    js=asset_text(ROOT/'assets/js/history_table.js'),isolate_styles=False)


def text(value,unknown='Belum diketahui'):
    return escape(str(value)) if value is not None and value!='' else unknown


def stored_money(value):
    """Format recorded JSON money; missing/unreadable is never a fabricated zero."""
    if value is None:return None
    try:amount=Decimal(str(value))
    except (InvalidOperation,ValueError,TypeError):return None
    return rupiah(amount) if amount.is_finite() else None


def timestamp(value):
    # Shared connection sets the MySQL session timezone to UTC.
    if value is None:return 'Belum tercatat'
    local=value+timedelta(hours=7)
    month=('Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des')[local.month-1]
    return f'{local.day:02d} {month} {local.year}, {local:%H.%M} WIB'


def iso_timestamp(value):
    if not value or not isinstance(value,str):return 'Belum tercatat'
    try:parsed=datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ')
    except ValueError:return text(value)
    return timestamp(parsed)


def position(row):
    if row['position_date'] is None:return '<span class="ah-chip warning">● Belum diketahui</span>'
    return text(row['position_date'].strftime('%d-%m-%Y'))+('' if row['position_date_status']=='confirmed' else '<small>Belum dikonfirmasi</small>')


def changed():
    st.session_state['ah_page']=1
    close_detail()


def reset():
    close_detail()
    for key,value in DEFAULTS.items():st.session_state[key]=value


def move(delta):
    st.session_state['ah_page']+=delta
    close_detail()


def close_detail():
    previous=st.session_state.get('ah_selected')
    if previous is not None:
        st.session_state.pop(f'ah_rollback_confirm_{previous}',None)
        st.session_state.pop(f'ah_rollback_reason_{previous}',None)
    st.session_state['ah_selected']=None


def open_detail():
    raw=st.session_state.get('ah_table',{}).get('open')
    if isinstance(raw,str) and raw.isascii() and raw.isdecimal() and int(raw) in st.session_state.get('ah_visible_ids',[]):
        st.session_state['ah_selected']=int(raw)


def current_panel(current):
    cards=[]
    for kind,label in [('active','Pembiayaan Aktif'),('historical','Pembiayaan Historis')]:
        row=current[kind]
        cards.append('<div class="ah-source '+('active' if row else '')+'"><div class="ah-source-top"><span>● '+label+'</span><span class="ah-chip '+('active' if row else '')+'">'+('AKTIF' if row else 'BELUM DITERBITKAN')+'</span></div><strong>'+text(row['report_name'] if row else None,'Belum ada sumber terpublikasi')+'</strong><p>'+('Tanggal posisi '+('belum diketahui.' if row['position_date'] is None else text(row['position_date'])+'.') if row else 'Belum digunakan sebagai sumber dashboard.')+'</p></div>')
    st.html('<section class="ah-panel"><div class="ah-section"><div><h2>Sumber Dashboard Saat Ini</h2></div></div><div class="ah-current">'+''.join(cards)+'</div></section>')


def filters():
    with st.container(key='ah_filters'):
        columns=st.columns([3.0,1.6,1.9,2.0,1.5],gap='small',vertical_alignment='bottom')
        with columns[0]:st.text_input('Cari nama laporan atau file',key='ah_search',placeholder='Cari nama laporan atau file…',label_visibility='collapsed',icon=':material/search:',max_chars=180,on_change=changed)
        with columns[1]:st.selectbox('Jenis',list(KINDS),format_func=KINDS.get,key='ah_kind',on_change=changed,placeholder='Semua Jenis')
        with columns[2]:st.selectbox('Status',list(STATUSES),format_func=STATUSES.get,key='ah_status',on_change=changed,placeholder='Semua Status')
        with columns[3]:st.selectbox('Urutkan',list(SORTS),format_func=SORTS.get,key='ah_sort',on_change=changed)
        with columns[4]:st.button('Reset filter',key='ah_reset',on_click=reset,icon=':material/restart_alt:',width='stretch')


def table(result):
    st.session_state['ah_visible_ids']=[r['dataset_version_id'] for r in result['rows']]
    rows=[]
    for row in result['rows']:
        state='published' if row['publication_id'] else row['status']
        usage='✓ Digunakan dashboard' if row['is_current'] else 'Pernah diterbitkan' if row['publication_id'] else 'Belum digunakan'
        cells=['<strong>'+text(row['report_name'],'Nama laporan belum tercatat')+'</strong><small class="ah-file">'+text(row['filenames'],'Berkas belum tercatat')+'</small>',
            '<span class="ah-kind '+row['dataset_kind']+'">'+KINDS[row['dataset_kind']]+'</span>',
            '<small>Unggah</small><time>'+text(timestamp(row['uploaded_at']))+'</time><small>'+text(row['uploaders'],'Pengunggah belum tercatat')+'</small><small class="ah-published-time">Publikasi: '+text(timestamp(row['published_at']))+'</small>',position(row),
            '<span class="ah-chip '+state+'">'+LABELS.get(state,text(state))+'</span>',
            '<span class="'+('ah-usage' if row['is_current'] else '')+'">'+usage+'</span>',
            '<button type="button" data-detail="'+str(row['dataset_version_id'])+'" aria-label="Lihat detail '+text(row['report_name'] or 'laporan')+'">Lihat Detail →</button>']
        rows.append('<tr>'+''.join('<td>'+cell+'</td>' for cell in cells)+'</tr>')
    if rows:
        columns=('Laporan / File','Jenis Data','Waktu Unggah / Publikasi','Tanggal Posisi','Status Proses','Penggunaan','Aksi')
        heading=''.join('<th scope="col">'+h+'</th>' for h in columns)
        markup='<table class="ah-table"><thead><tr>'+heading+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
        html=scrollable_table(markup, css_class='ah-scroll', label='Tabel riwayat unggahan')
    else:
        html='<div class="ah-empty" role="status">Tidak ada riwayat yang sesuai filter.</div>'
    with st.container(key='ah_inventory'):
        summary=result['summary']
        st.html('<div class="ah-result-summary"><strong>'+number(summary['total'])+' versi dalam hasil filter</strong><span>'+number(summary['ready'])+' siap diterbitkan · '+number(summary['published'])+' terbitan ('+number(summary['current'])+' sedang dipakai) · '+number(summary['invalid'])+' perlu perbaikan</span></div>')
        _TABLE(data={'html':html},key='ah_table',on_open_change=open_detail)
        with st.container(key='ah_toolbar'):
            a,b,c,d,e=st.columns([2.8,1.2,1.6,.9,1.6],gap='small',vertical_alignment='center')
            start=(result['page']-1)*result['page_size']+1 if summary['total'] else 0
            with a:st.markdown(f"Menampilkan **{start}–{start+len(rows)-1 if rows else 0} dari {number(summary['total'])}** versi")
            with b:st.selectbox('Baris per halaman',[5,10,25,50],key='ah_size',on_change=changed,label_visibility='collapsed')
            with c:st.button('Sebelumnya',key='ah_prev',on_click=move,args=(-1,),disabled=result['page']==1,width='stretch')
            with d:st.markdown(f"<div class='ah-page-indicator'><strong>{result['page']} / {result['pages']}</strong></div>",unsafe_allow_html=True)
            with e:st.button('Berikutnya',key='ah_next',on_click=move,args=(1,),disabled=result['page']==result['pages'],width='stretch')


def pairs(entries):
    st.html('<dl>'+''.join('<div><dt>'+text(k)+'</dt><dd>'+text(v)+'</dd></div>' for k,v in entries)+'</dl>')


def _comparison_card(label, row, *, kind, publication_id=None, target=False):
    cls = 'ah-compare-card target' if target else 'ah-compare-card'
    if not row:
        return (
            f'<div class="{cls}">'
            f'<span class="ah-compare-label">{escape(label)}</span>'
            f'<strong>Belum ada publikasi aktif</strong>'
            f'<small>Belum ada sumber yang tayang untuk jenis {escape(KINDS[kind])}.</small>'
            f'</div>'
        )
    pub_id = publication_id if publication_id is not None else row.get('publication_id')
    pos_text = (
        f"Tanggal posisi: {row['position_date'].strftime('%d-%m-%Y')}"
        if row.get('position_date') is not None
        else ('Tanggal posisi: Belum diketahui' if kind == 'active' else f"Publikasi: {timestamp(row.get('published_at'))}")
    )
    return (
        f'<div class="{cls}">'
        f'<span class="ah-compare-label">{escape(label)}</span>'
        f'<strong>{text(row.get("report_name"), "Nama laporan belum tercatat")}</strong>'
        f'<small>Publikasi #{text(pub_id)} · Versi #{text(row.get("dataset_version_id"))}</small>'
        f'<small>{escape(pos_text)}</small>'
        f'</div>'
    )


def _reactivation_log_html(entries):
    items = []
    for entry in reversed(entries):
        actor = text(entry.get('reactivated_by_name') or entry.get('reactivated_by'), 'Admin')
        from_id = entry.get('from_publication_id')
        to_id = entry.get('to_publication_id')
        transition = f'Publikasi #{from_id} → #{to_id}' if from_id is not None else f'Diaktifkan ke publikasi #{to_id}'
        reason = entry.get('reason')
        reason_html = f'<small>Alasan: {text(reason)}</small>' if reason else ''
        items.append(
            '<li>'
            f'<strong>{escape(iso_timestamp(entry.get("reactivated_at")))}</strong>'
            f'<span> · oleh {actor} · {escape(transition)}</span>'
            f'{reason_html}'
            '</li>'
        )
    return '<div class="ah-rollback-log"><h4>Riwayat pengaktifan kembali</h4><ul>' + ''.join(items) + '</ul></div>'


@st.dialog('Detail Riwayat Unggahan',width='medium',on_dismiss=close_detail)
def detail_dialog(identifier):
    page_guard('admin')
    detail=admin.call(read_admin_history_detail,identifier)
    row=detail['version']
    with st.container(key='ah_detail'):
        st.subheader(row['report_name'] or 'Nama laporan belum tercatat')
        scope=row['scope_description']
        try:
            parsed=json.loads(scope)
            scope=parsed.get('report_metadata',{}).get('scope_description') if isinstance(parsed,dict) else None
        except (ValueError,TypeError):pass
        filenames=' · '.join(dict.fromkeys(s['original_filename'] for s in detail['sources'] if s['source_role']!='reference_dictionary'))
        pairs([('Versi dataset',identifier),('Berkas sumber',filenames or None),('Jenis dataset',KINDS[row['dataset_kind']]),('Status kandidat',LABELS.get(row['status'],row['status'])),
               ('Waktu unggah',timestamp(row['uploaded_at'])),('Pengunggah',row['uploaders']),
               ('Tanggal posisi',row['position_date']),('Status tanggal posisi',row['position_date_status']),
               ('Waktu ekspor',row['export_date'] or row['export_period_text']),('Cakupan',scope)])
        st.markdown('### Hasil validasi tersimpan')
        counts=detail['finding_counts']
        st.caption(f"{counts['blocking']} penghambat · {counts['warning']} warning · {counts['information']} informasi.")
        if not detail['findings']:st.info('Tidak ada temuan rinci yang tercatat. Ketiadaan catatan bukan bukti seluruh pemeriksaan lulus.')
        for finding in detail['findings']:
            impact=admin.WARNING_IMPACT.get(finding['rule_code'])
            severity={'blocking':'Penghambat','warning':'Warning','information':'Informasi'}[finding['severity']]
            st.html('<div class="ah-finding '+finding['severity']+'"><strong>'+severity+' · '+text(finding['rule_code'])+'</strong><small>'+text(finding['field_name'],'Laporan')+' · Baris '+text(finding['source_row_number'],'—')+'</small><p>'+text(finding['message'])+'</p>'+('<small>Dampak: '+text(impact)+'</small>' if impact else '')+'</div>')
        if sum(counts.values())>detail['findings_limit']:st.caption('Maksimal 100 temuan rinci ditampilkan; jumlah di atas mencakup seluruh temuan.')
        st.markdown('### Rekonsiliasi tersimpan')
        if not detail['reconciliation']:st.info('Rekonsiliasi tidak tercatat.')
        for control in detail['reconciliation']:
            st.caption('Catatan '+timestamp(control['created_at'])+'; bukan rekonsiliasi baru.')
            if control['summary']:
                saved=control['summary'];totals=saved.get('totals') or {}
                pairs([('Baris tersimpan',saved.get('rows')),('Rekening unik',saved.get('unique_accounts')),
                       *[(label,stored_money(totals.get(key))) for label,key in
                         [('Pinjaman awal','jml_pinjaman'),('Outstanding pokok','saldo_nominatif'),('Tunggakan pokok','tunggakan_pokok')]]])
            else:st.caption('Ringkasan tersimpan tidak dapat dibaca.')
        publication=detail['publication']
        st.markdown('### Publikasi')
        if publication:
            pairs([('Penggunaan','Digunakan dashboard' if publication['is_current'] else 'Pernah diterbitkan; bukan sumber dashboard saat ini'),
                   ('Waktu publikasi',timestamp(publication['published_at'])),('Diterbitkan oleh',publication['published_by']),
                   ('ID publikasi',publication['publication_id']),('Publikasi sebelumnya',publication['previous_publication_id']),('Versi kamus',publication['reference_dataset_version_id'])])
            if publication.get('reactivations'):
                st.html(_reactivation_log_html(publication['reactivations']))
            if publication.get('can_reactivate'):
                current_for_kind=detail['current'].get(row['dataset_kind'])
                with st.container(key='ah_rollback_panel'):
                    st.html(
                        '<div class="ah-rollback-head">'
                        '<h4>Aktifkan Kembali ke Dashboard</h4>'
                        '<p>Mengalihkan penunjuk sumber dashboard pimpinan ke publikasi terdahulu ini tanpa menghapus riwayat atau mengubah data tersimpan.</p>'
                        '</div>'
                        '<div class="ah-rollback-compare">'
                        + _comparison_card('Sedang tayang saat ini', current_for_kind, kind=row['dataset_kind'])
                        + _comparison_card('Akan diaktifkan ke dashboard', row, kind=row['dataset_kind'], publication_id=publication['publication_id'], target=True)
                        + '</div>'
                    )
                    reason=st.text_input(
                        'Alasan pengaktifan kembali (opsional)',
                        key=f'ah_rollback_reason_{identifier}',
                        max_chars=250,
                        placeholder='Contoh: Mengembalikan versi sebelumnya sambil meninjau unggahan baru',
                    )
                    confirmed=st.checkbox(
                        'Saya telah memeriksa perbandingan versi aktif dan target, serta menyetujui pengalihan dashboard pimpinan ke publikasi ini.',
                        key=f'ah_rollback_confirm_{identifier}',
                    )
                    if not confirmed:
                        admin.action_hint('Tombol Aktifkan Kembali nonaktif: centang kotak persetujuan perbandingan di atas terlebih dahulu.')
                    if st.button(
                        'Aktifkan Kembali ke Dashboard',
                        key=f'ah_rollback_submit_{identifier}',
                        type='primary',
                        disabled=not confirmed,
                        icon=':material/history:',
                    ):
                        reactivated=admin.call(
                            reactivate_admin_publication,
                            publication['publication_id'],
                            dataset_kind=row['dataset_kind'],
                            expected_current_publication_id=(
                                current_for_kind['publication_id'] if current_for_kind else None
                            ),
                            confirmed=confirmed,
                            reason=reason,
                        )
                        st.session_state['ah_notice']=(
                            f"Publikasi #{reactivated['publication_id']} ({reactivated['report_name']}) "
                            f"berhasil diaktifkan kembali ke dashboard ({KINDS[reactivated['dataset_kind']]})."
                        )
                        close_detail()
                        st.rerun()
        else:st.info('Versi ini belum pernah diterbitkan.')
        with st.expander('Berkas, fingerprint & versi aturan',key='ah_source_details',on_change='rerun') as sources:
            if sources.open:
                pairs([('Versi dataset',identifier),('Dibuat',timestamp(row['created_at'])),('Skema',row['schema_version']),('Pemetaan',row['mapping_version']),('Validasi',row['validation_rule_version'])])
                for source in detail['sources']:
                    pairs([('File',source['original_filename']),('Peran sumber',source['source_role']),('Sheet',source['sheet_name']),('Ukuran byte',source['byte_size']),('SHA-256',source['file_sha256']),('Pengunggah',source['uploaded_by'])])
        st.caption('Penghapusan versi dan unduh berkas sumber tidak tersedia agar jejak audit tetap utuh. Pengaktifan kembali hanya mengalihkan penunjuk dashboard ke publikasi terdahulu yang valid.')
        if st.button('Tutup Detail',key='ah_close'):
            close_detail()
            st.rerun()


def render():
    for key,value in DEFAULTS.items():st.session_state.setdefault(key,value)
    st.html('<style>'+asset_text(ROOT/'assets/css/admin_modern_shell.css')+asset_text(ROOT/'assets/css/admin_history.css')+'</style>')
    with st.container(key='admin_page'),st.container(key='admin_history_page'),st.container(key='admin_history_redesign'):
        left,right=st.columns([4,1.8],vertical_alignment='center')
        with left:page_header('Riwayat Unggahan')
        with right,st.container(key='ah_new_upload',horizontal=True,horizontal_alignment='right'):st.page_link(ROOT/'pages/admin/upload.py',label='Unggah Data Baru',icon=':material/add:')
        if st.session_state.get('ah_notice'):st.success(st.session_state.pop('ah_notice'))
        top=st.container()
        filters()
        result=admin.call(read_admin_history,search=st.session_state['ah_search'],kind=st.session_state['ah_kind'],status=st.session_state['ah_status'],sort=st.session_state['ah_sort'],page=st.session_state['ah_page'],page_size=st.session_state['ah_size'])
        st.session_state['ah_page']=result['page']
        with top:current_panel(result['current'])
        table(result)
        st.html('<aside class="ah-governance">Verifikasi gagal yang tidak tercatat tidak muncul di riwayat.</aside>')
        st.html('<footer class="ah-footer">Sistem Business Intelligence KSPPS BMT Lubuk Malako • Modul Administrasi &amp; Riwayat Unggahan</footer>')
        if st.session_state['ah_selected'] in st.session_state.get('ah_visible_ids',[]):detail_dialog(st.session_state['ah_selected'])
