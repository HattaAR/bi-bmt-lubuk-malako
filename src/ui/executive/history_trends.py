"""Presentation of report history and position comparisons."""
from collections import Counter
from html import escape
import re

import streamlit as st

from src.ui.executive.layout import CATEGORIES
from src.ui.executive.motion import scope_attributes, stage_attributes
from src.ui.shared.design import scrollable_table
from src.ui.shared.formatters import number, percent, rupiah
from src.ui.shared.header import page_header

EARLY_KEY = "trend_position_early"
LATE_KEY = "trend_position_late"

REASONS={
 'no_publication':'Belum ada laporan pembiayaan aktif yang dipublikasikan.',
 'insufficient_confirmed_positions':'Belum tersedia dua tanggal posisi terkonfirmasi yang berbeda.',
 'source_identity_missing':'Identitas sumber laporan pembanding belum lengkap.',
 'repeated_source':'Pengulangan sumber yang sama tidak membentuk periode posisi baru.',
 'definitions_unverified':'Definisi atau transformasi antarversi berbeda dan belum disahkan sebanding.',
 'scope_unverified':'Tanggal posisi tersedia, tetapi kesebandingan cakupan bisnis belum disahkan.'}


def readiness_text(ready):
    if ready["reason"] == "insufficient_confirmed_positions":
        if ready["distinct_confirmed_positions"] == 1:
            return "Baru tersedia satu tanggal posisi terkonfirmasi."
        return "Belum ada tanggal posisi terkonfirmasi."
    return REASONS[ready["reason"]]


def unavailable_text(ready):
    reason = readiness_text(ready)
    return 'Tren belum tersedia: ' + reason[:1].lower() + reason[1:]


def export_text(row):
    if row.get('export_date'):return row['export_date'].strftime('%d-%m-%Y')
    return row.get('export_period_text') or 'Belum tercatat'


def position_text(row):
    if row.get('position_date') and row.get('position_date_status')=='confirmed':return row['position_date'].strftime('%d-%m-%Y')
    return ((row['position_date'].strftime('%d-%m-%Y')+' · ') if row.get('position_date') else '')+'Belum dikonfirmasi'


def event_time(value):
    return value.strftime('%d-%m-%Y %H:%M') if value else 'Belum tercatat'


def report_name(row):
    name = row.get('report_name') or ''
    if name and not (re.fullmatch(r'[a-fA-F0-9]{32,64}', name)
                     or name.startswith(('active-candidate:', 'reference-candidate:'))):
        return name
    return 'Pembiayaan aktif'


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
        return '<section class="rt-current"><h2>Belum ada publikasi aktif</h2></section>'
    return ('<section class="rt-current"><div><span class="rt-eyebrow">DIPAKAI DASHBOARD</span>'
            f'<h2>{escape(report_name(row))}</h2><p>{escape(source_text(row))} · {number(row["contracts"])} kontrak</p></div>'
            f'<div class="rt-position"><span>Tanggal posisi</span><strong>{escape(position_text(row))}</strong>'
            f'<small>Ekspor: {escape(export_text(row))}</small></div></section>')


def reports_html(reports,current,position_versions=()):
    rows=[]
    date_counts = Counter(r["position_date"] for r in reports if r["position_date_status"] == "confirmed"
                          and r["position_date"] is not None)
    for row in reports:
        active=is_current(row,current)
        position = escape(position_text(row))
        if row["position_date"] and row["position_date_status"] == "confirmed":
            position += '<small>Terkonfirmasi</small>'
            if date_counts[row["position_date"]] > 1:
                suffix = ("Versi berlaku untuk posisi ini" if row["publication_id"] in position_versions
                          else "Versi lain pada posisi yang sama")
                position += f'<small>{suffix}</small>'
        cells=(f'<strong>{escape(report_name(row))}</strong><small>{escape(source_text(row))} · {number(row["contracts"])} kontrak</small>',
               position,escape(export_text(row)),escape(event_time(uploaded_at(row))),escape(event_time(row.get('published_at'))),
               '<span class="rt-status'+(' rt-status-current' if active else '')+'">'+('Dipakai dashboard' if active else 'Pernah diterbitkan')+'</span>')
        rows.append('<tr data-publication="'+str(int(row['publication_id']))+'" data-current="'+str(active).lower()+'">'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
    body=''.join(rows) if rows else '<tr><td colspan="6">Belum ada laporan aktif terpublikasi. Kandidat siap dan kamus tidak dihitung sebagai laporan posisi.</td></tr>'
    table = ('<table><thead><tr><th>Laporan / Sumber</th><th>Tanggal Posisi</th><th>Ekspor</th>'
             '<th>Unggah Sumber (UTC)</th><th>Publikasi (UTC)</th><th>Penggunaan</th>'
             '</tr></thead><tbody>'+body+'</tbody></table>')
    return scrollable_table(table, css_class='rt-table-scroll', label='Riwayat laporan terpublikasi')


def detail_html(row,current):
    values=(('Tanggal posisi',position_text(row)),('Status tanggal posisi',row.get('position_date_status') or 'Belum tercatat'),
            ('Waktu ekspor',export_text(row)),('Unggah pertama sumber (UTC)',event_time(uploaded_at(row))),
            ('Publikasi (UTC)',event_time(row.get('published_at'))),('Pencatatan versi (UTC)',event_time(row.get('created_at'))),
            ('Jumlah kontrak',number(row['contracts'])),('Penggunaan','Dipakai dashboard' if is_current(row,current) else 'Pernah diterbitkan'),
            ('ID publikasi',row.get('publication_id')),('ID versi dataset',row.get('dataset_version_id')),
            ('ID versi kamus',row.get('reference_dataset_version_id')),
            ('SHA-256 sumber utama',' / '.join(row.get('source_hashes', [])) or None),
            ('Versi skema',row.get('schema_version')),('Versi pemetaan',row.get('mapping_version')),
            ('Versi validasi',row.get('validation_rule_version')))
    source_rows=''.join('<tr><td>'+escape(s['filename'])+'</td><td>'+escape(s['sheet'])+'</td><td>'+escape(event_time(s.get('uploaded_at')))+'</td></tr>' for s in row['sources'])
    sources='<p>Sumber belum tercatat.</p>'
    if source_rows:
        table=('<table><thead><tr><th>File sumber utama</th><th>Sheet</th><th>Unggah (UTC)</th>'
               '</tr></thead><tbody>'+source_rows+'</tbody></table>')
        sources=scrollable_table(table, css_class='rt-table-scroll', label='File sumber utama')
    return ('<section class="rt-detail"><h3>'+escape(report_name(row))+'</h3><dl>'+''.join('<div><dt>'+label+'</dt><dd>'+escape(str(value) if value is not None else 'Belum tercatat')+'</dd></div>' for label,value in values)+'</dl>'+sources+'</section>')


def event_rows(inventory):
    return [{'Laporan':report_name(r),'Status kandidat':r['status'],
             'Sumber utama':source_text(r),'Pencatatan versi (UTC)':event_time(r['created_at']),
             'Unggah sumber (UTC)':event_time(uploaded_at(r)),
             'Publikasi (UTC)':event_time(r['published_at']) if r['published_at'] else 'Belum dipublikasikan'} for r in inventory]


def _signed(value, formatter):
    prefix = "+" if value > 0 else "−" if value < 0 else ""
    return prefix + formatter(abs(value))


def comparison_html(result, before, after, metric):
    comparison = result["comparison"]
    periods = [position_text(row) for row in (before, after)]
    cards = []
    for key, label, formatter, delta_formatter in (
        ("active_contracts", "Kontrak aktif", number, number),
        ("outstanding_principal", "Sisa pokok", rupiah, rupiah),
        ("overdue_principal", "Tunggakan pokok", rupiah, rupiah),
        ("npf_percent", "NPF", percent, lambda value: number(value, 2) + " poin persentase"),
    ):
        if key not in comparison["metrics"]:
            continue
        a, b, delta = comparison["metrics"][key]
        cards.append(
            f'<article class="rt-kpi" data-metric="{key}"><h3>{label}</h3>'
            f'<dl><div><dt>{periods[0]}</dt><dd>{formatter(a)}</dd></div>'
            f'<div><dt>{periods[1]}</dt><dd>{formatter(b)}</dd></div>'
            f'<div><dt>Selisih</dt><dd>{_signed(delta, delta_formatter)}</dd></div></dl></article>'
        )
    selected_unit = number if metric == "contracts" else rupiah
    selected_label = "Jumlah kontrak" if metric == "contracts" else "Sisa pokok"
    composition = comparison["composition"]
    max_amount = max(max(values[metric][:2]) for values in composition.values())
    chart_rows, table_rows = [], []
    for code, values in composition.items():
        name = CATEGORIES[code][0]
        period_bars = []
        for index, amount in enumerate(values[metric][:2]):
            width = amount * 100 / max_amount if max_amount else 0
            mark = (
                f'<i data-bmt-stage-bar data-bmt-visual-key="{code}:{index}" '
                f'data-bmt-geometry="{amount}|{width}" style="width:{width}%"></i>'
            ) if width else ""
            period_bars.append(
                f'<div class="rt-pair-bar"><span>{periods[index]}</span>'
                f'<div class="rt-pair-track rt-period-{index}" aria-hidden="true">{mark}</div>'
                f'<strong>{selected_unit(amount)}</strong></div>'
            )
        chart_rows.append(f'<div class="rt-pair-category"><h3>{name}</h3>{"".join(period_bars)}</div>')
        cells = []
        for key, formatter in (("contracts", number), ("outstanding_principal", rupiah)):
            a, b, delta = values[key]
            cells.extend((formatter(a), formatter(b), _signed(delta, formatter)))
        table_rows.append(f'<tr><th scope="row">{name}</th>{"".join(f"<td>{cell}</td>" for cell in cells)}</tr>')
    scope = stage_attributes(
        dict(result, metric=metric, filters={"positions": [before["publication_id"], after["publication_id"]]}),
        "Riwayat & Tren", "trend-comparison",
    )
    differences = (
        '<table><thead><tr><th rowspan="2" scope="col">Kolektibilitas</th>'
        '<th colspan="3" scope="colgroup">Jumlah kontrak</th><th colspan="3" scope="colgroup">Sisa pokok</th></tr>'
        '<tr>' + '<th scope="col">Awal</th><th scope="col">Akhir</th><th scope="col">Selisih</th>' * 2 +
        f'</tr></thead><tbody>{"".join(table_rows)}</tbody></table>'
    )
    return (
        f'<section class="rt-comparison" {scope} data-bmt-stage-enter>'
        f'<div class="rt-kpis">{"".join(cards)}</div>'
        f'<figure class="rt-pair-chart"><figcaption>{selected_label} per kolektibilitas</figcaption>'
        f'{"".join(chart_rows)}<p>Skala bersama. Awal 0 · Batas {selected_unit(max_amount)}.</p></figure>'
        +scrollable_table(differences, css_class='rt-table-scroll rt-delta-table', label='Selisih per kolektibilitas')
        +'</section>'
    )


def render_comparison(result):
    by_id = {r["publication_id"]: r for r in result["reports"]}
    pairs = result["pairs"]
    early_options = sorted({a for a, _ in pairs}, key=lambda uid: by_id[uid]["position_date"])
    if st.session_state.get(EARLY_KEY) not in early_options:
        st.session_state.pop(EARLY_KEY, None)

    def label(uid):
        row = by_id[uid]
        return f'{position_text(row)} · {report_name(row)}'

    st.subheader("Perbandingan antarperiode")
    st.caption("Mode sintetis. Pilihan tersedia untuk pasangan dengan bukti kesebandingan.")
    early_col, late_col = st.columns(2)
    with early_col:
        early = st.selectbox("Periode awal", early_options, index=None, key=EARLY_KEY, format_func=label)
    late_options = sorted((b for a, b in pairs if a == early), key=lambda uid: by_id[uid]["position_date"])
    if st.session_state.get(LATE_KEY) not in late_options:
        st.session_state.pop(LATE_KEY, None)
    with late_col:
        late = st.selectbox("Periode akhir", late_options, index=None, key=LATE_KEY,
                            format_func=label, disabled=not late_options)
    if result["comparison_error"]:
        st.info("KPI pasangan ini belum dapat dibandingkan karena data atau kamus laporan tidak lengkap.")
    if not result["comparison"] or (early, late) not in pairs:
        return
    metric = st.segmented_control("Ukuran grafik", ("contracts", "outstanding_principal"), default="contracts",
                                  required=True, key="trend_chart_metric",
                                  format_func=lambda key: "Jumlah kontrak" if key == "contracts" else "Sisa pokok")
    st.html(comparison_html(result, by_id[early], by_id[late], metric))
    if "npf_percent" in result["comparison"]["metrics"]:
        st.caption("NPF adalah sisa pokok KL, D, dan M dibagi total sisa pokok pokok. Selisih dua NPF menggunakan poin persentase.")
    else:
        st.caption("NPF belum tersedia untuk kedua periode. Perbandingan NPF memerlukan kolektibilitas lengkap dan sisa pokok positif pada masing-masing posisi.")


def _open_condition():
    st.session_state['bagian'] = 'Kondisi Portofolio'


def render_history_tab(header_container=None):
    from src.auth.actions import read_history_trends
    from src.auth.ui import protected_action
    from src.ui.executive.layout import modern_shell_css
    from src.ui.shared.assets import asset_text
    from src.ui.shared.paths import ROOT

    with st.container(key='executive_history_trends_page'),st.container(key='history_redesign'):
        st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/history_trends.css')+'</style>')
        result=protected_action(read_history_trends, early_id=st.session_state.get(EARLY_KEY),
                                late_id=st.session_state.get(LATE_KEY))
        ready=result['readiness'];current=result['current']
        current_report=next((r for r in result['reports'] if current and r['publication_id']==current['publication_id']),None)
        if header_container is not None:
            with header_container:
                page_header('Ringkasan Portofolio',publication=current_report,show_position=True)
        else:
            page_header('Ringkasan Portofolio',publication=current_report,show_position=True)
        with st.container(key='trend_availability'):
            st.html(current_html(current_report))
        with st.container(key='trend_reports',border=True):
            st.html('<section class="rt-reports-frame" '+motion_attributes(result)+' data-bmt-history-enter><div class="rt-section-heading"><div><h2>Riwayat Laporan Terpublikasi</h2></div><span>'+number(len(result['reports']))+' laporan</span></div>'+reports_html(result['reports'],current,result['position_versions'])+'</section>')
            with st.expander('Detail metadata laporan',key='trend_report_details',on_change='rerun') as detail:
                if detail.open:
                    if result['reports']:
                        by_id={r['publication_id']:r for r in result['reports']}
                        if st.session_state.get('trend_report_selection') not in by_id:st.session_state['trend_report_selection']=next(iter(by_id))
                        chosen=st.selectbox('Laporan terpublikasi',list(by_id),key='trend_report_selection',format_func=lambda value:report_name(by_id[value])+' · '+event_time(by_id[value]['published_at']))
                        st.html('<div class="rt-detail-motion" '+motion_attributes(result,detail=chosen)+' data-bmt-history-detail>'+detail_html(by_id[chosen],current)+'</div>')
                    else:st.info('Belum ada metadata laporan terpublikasi yang dapat dibuka.')
        with st.container(key='trend_panel',border=True):
            if ready['available']:
                render_comparison(result)
            else:
                with st.container(key='trend_empty'):
                    st.html('<section class="rt-trend-unavailable"><h2>'+escape(unavailable_text(ready))+'</h2></section>')
                    st.button('Lihat Kondisi Saat Ini', icon=':material/arrow_forward:', on_click=_open_condition)
        with st.container(key='trend_history_details'):
            with st.expander('Riwayat pencatatan, unggah, dan publikasi',icon=':material/history:',key='trend_event_history',on_change='rerun') as history:
                if history.open:
                    st.caption('Peristiwa administrasi dalam UTC, bukan tren kondisi pembiayaan. Kandidat ready belum menjadi laporan terpublikasi.')
                    if result['inventory']:st.dataframe(event_rows(result['inventory']),hide_index=True,width='stretch')
                    else:st.info('Belum ada versi pembiayaan aktif yang tercatat.')
