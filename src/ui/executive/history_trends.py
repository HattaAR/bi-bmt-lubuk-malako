"""Referensi desain UI: report history is distinct from unavailable position trends."""
from html import escape
from src.ui.shared.formatters import number
from src.ui.executive.motion import scope_attributes

REASONS={
 'no_publication':'Belum ada laporan pembiayaan aktif yang dipublikasikan.',
 'insufficient_confirmed_positions':'Belum tersedia dua tanggal posisi terkonfirmasi yang berbeda.',
 'source_identity_missing':'Identitas sumber laporan pembanding belum lengkap.',
 'repeated_source':'Pengulangan sumber yang sama tidak membentuk periode posisi baru.',
 'definitions_unverified':'Definisi atau transformasi antarversi berbeda dan belum disahkan sebanding.',
 'scope_unverified':'Tanggal posisi tersedia, tetapi kesebandingan cakupan bisnis belum disahkan.'}


def export_text(row):
    if row.get('export_date'):return row['export_date'].strftime('%d-%m-%Y')
    return row.get('export_period_text') or 'Belum tercatat'


def position_text(row):
    if row.get('position_date') and row.get('position_date_status')=='confirmed':return row['position_date'].strftime('%d-%m-%Y')
    return ((row['position_date'].strftime('%d-%m-%Y')+' · ') if row.get('position_date') else '')+'Belum dikonfirmasi'


def event_time(value):
    return value.strftime('%d-%m-%Y %H:%M') if value else 'Belum tercatat'


def report_name(row):
    return row.get('report_name') or 'Nama laporan belum tercatat'


def source_text(row):
    return ' / '.join(s['filename'] for s in row['sources']) or 'Sumber belum tercatat'


def uploaded_at(row):
    known=[s['uploaded_at'] for s in row['sources'] if s.get('uploaded_at') is not None]
    return min(known) if known else None


def is_current(row,current):
    return current is not None and current['publication_id']==row['publication_id']


def motion_attributes(result,*,detail=None):
    return scope_attributes(dict(result,metric={'detail':detail} if detail is not None else None),
                            'Riwayat & Tren')+' data-bmt-motion="history"'


def current_html(row):
    if row is None:
        return '<section class="rt-current"><div><span class="rt-eyebrow">SUMBER DASHBOARD</span><h2>Belum ada publikasi aktif</h2><p>Unggahan dan kandidat siap belum menjadi sumber dashboard.</p></div></section>'
    return ('<section class="rt-current"><div><span class="rt-eyebrow">DIPAKAI DASHBOARD</span>'
            f'<h2>{escape(report_name(row))}</h2><p>{escape(source_text(row))} · {number(row["contracts"])} kontrak</p></div>'
            f'<div class="rt-position"><span>Tanggal posisi</span><strong>{escape(position_text(row))}</strong>'
            f'<small>Ekspor: {escape(export_text(row))}</small></div></section>')


def reports_html(reports,current):
    rows=[]
    for row in reports:
        active=is_current(row,current)
        cells=(f'<strong>{escape(report_name(row))}</strong><small>{escape(source_text(row))} · {number(row["contracts"])} kontrak</small>',
               escape(position_text(row)),escape(event_time(uploaded_at(row))),escape(event_time(row.get('published_at'))),
               '<span class="rt-status'+(' rt-status-current' if active else '')+'">'+('Dipakai dashboard' if active else 'Pernah diterbitkan')+'</span>')
        rows.append('<tr data-publication="'+str(int(row['publication_id']))+'" data-current="'+str(active).lower()+'">'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
    body=''.join(rows) if rows else '<tr><td colspan="5">Belum ada laporan aktif terpublikasi. Kandidat siap dan kamus tidak dihitung sebagai laporan posisi.</td></tr>'
    return ('<div class="rt-table-scroll" tabindex="0" role="region" aria-label="Riwayat laporan terpublikasi"><table><thead><tr>'
            '<th>Laporan / Sumber</th><th>Tanggal Posisi</th><th>Unggah Sumber (UTC)</th><th>Publikasi (UTC)</th><th>Penggunaan</th>'
            '</tr></thead><tbody>'+body+'</tbody></table></div>'
            '<p class="rt-table-note">Unggah adalah waktu pertama sumber utama yang tercatat. Unggah, ekspor, dan publikasi tidak menggantikan tanggal posisi.</p>')


def detail_html(row,current):
    values=(('Tanggal posisi',position_text(row)),('Status tanggal posisi',row.get('position_date_status') or 'Belum tercatat'),
            ('Waktu ekspor',export_text(row)),('Unggah pertama sumber (UTC)',event_time(uploaded_at(row))),
            ('Publikasi (UTC)',event_time(row.get('published_at'))),('Pencatatan versi (UTC)',event_time(row.get('created_at'))),
            ('Jumlah kontrak',number(row['contracts'])),('Penggunaan','Dipakai dashboard' if is_current(row,current) else 'Pernah diterbitkan'),
            ('Versi skema',row.get('schema_version')),('Versi pemetaan',row.get('mapping_version')),
            ('Versi validasi',row.get('validation_rule_version')))
    source_rows=''.join('<tr><td>'+escape(s['filename'])+'</td><td>'+escape(s['sheet'])+'</td><td>'+escape(event_time(s.get('uploaded_at')))+'</td></tr>' for s in row['sources'])
    sources=('<div class="rt-table-scroll"><table><thead><tr><th>File sumber utama</th><th>Sheet</th><th>Unggah (UTC)</th></tr></thead><tbody>'+source_rows+'</tbody></table></div>') if source_rows else '<p>Sumber belum tercatat.</p>'
    return ('<section class="rt-detail"><h3>'+escape(report_name(row))+'</h3><dl>'+''.join('<div><dt>'+label+'</dt><dd>'+escape(str(value) if value is not None else 'Belum tercatat')+'</dd></div>' for label,value in values)+'</dl>'+sources+'</section>')


def event_rows(inventory):
    return [{'Laporan':report_name(r),'Versi dataset':r['dataset_version_id'],'Status kandidat':r['status'],
             'Sumber utama':source_text(r),'Pencatatan versi (UTC)':event_time(r['created_at']),
             'Unggah sumber (UTC)':event_time(uploaded_at(r)),
             'Publikasi (UTC)':event_time(r['published_at']) if r['published_at'] else 'Belum dipublikasikan'} for r in inventory]
