"""Concentration decision page: rank groups by recorded principal arrears."""
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.services.concentration_groups import DIMENSIONS
from src.ui.executive.layout import CONCENTRATION_FILTERS,MONITOR_FILTERS,filters,portfolio_metrics_html
from src.ui.shared.formatters import compact_rupiah,number,rupiah,percent
from src.ui.shared.paths import ROOT
from src.ui.executive.motion import motion_scope,stage_attributes


DIMENSION_HEADINGS = {
    'sector': ('sektor', 'Sektor'),
    'tenor': ('tenor', 'Tenor'),
    'nominal': ('nominal awal', 'Nominal awal'),
}
METRICS = (
    ('outstanding_principal', 'outstanding_share_percent', 'Sisa pokok', 'outstanding'),
    ('overdue_principal', 'arrears_contribution_percent', 'Tunggakan pokok', 'arrears'),
)

_SORT_BINDER = st.components.v2.component(
    'concentration_table_sort',
    html='<span data-ca-sort-binder hidden></span>',
    js=(ROOT / 'assets/js/concentration_sort.js').read_text(encoding='utf-8'),
    isolate_styles=False,
)


def controls(context):
    # Keep unknown source labels selectable without a blank dropdown entry.
    display=dict(context,**{key:[dict(row,label=row['label'] or 'Tidak diketahui') for row in context[key]] for key in ('marketing','sectors')})
    filters(display, CONCENTRATION_FILTERS)


def summary_html(result):
    if result['status']=='empty_selection':
        attrs=' data-bmt-stage-empty '+stage_attributes(result,'Konsentrasi Portofolio','concentration-empty')
        return f'<div class="ca-summary"{attrs} data-concentration-scope="{motion_scope(result)}">{portfolio_metrics_html(result["totals"])}</div>'
    attrs=' '+stage_attributes(result,'Konsentrasi Portofolio','concentration-kpis')
    return (f'<div class="ca-summary"{attrs} data-concentration-scope="{motion_scope(result)}">'
            f'{portfolio_metrics_html(result["totals"], animate=True)}</div>')


def _amount(value):
    return 'Rp0' if value == 0 else compact_rupiah(value)


def _sort_cents(value):
    if value is None:
        return ''
    return str(int((value * 100).to_integral_value()))


def _finding(totals, outstanding, arrears):
    if totals['outstanding_principal'] is None:
        funding = 'Nilai sisa pokok belum lengkap.'
    else:
        funding = f'Dana terbesar ada di {outstanding["label"]} ({_amount(outstanding["outstanding_principal"])}).'

    if totals['overdue_principal'] is None:
        return f'{funding} Nilai tunggakan belum lengkap.'
    if totals['overdue_principal'] == 0:
        return f'{funding} Tidak ada tunggakan pada filter aktif.'

    overdue_amount = _amount(arrears['overdue_principal'])
    if totals['outstanding_principal'] is not None and outstanding['key'] == arrears['key']:
        return (f'{outstanding["label"]} memegang sisa pokok terbesar ({_amount(outstanding["outstanding_principal"])}) '
                f'sekaligus tunggakan terbesar ({overdue_amount}).')
    return f'{funding} Tunggakan terbesar ada di {arrears["label"]} ({overdue_amount}).'


def _metric_cell(group, metric, maximum, total):
    field, share_key, label, kind = metric
    amount = group[field]
    share = group[share_key]
    strongest = amount is not None and amount == maximum and (kind == 'outstanding' or amount > 0)
    value_tag = 'strong' if strongest else 'span'
    contribution = (f'{percent(share)} dari total' if share is not None else
                    '0,00%' if kind == 'arrears' and amount == total == 0 else 'Porsi tidak tersedia')
    bar = ''
    if amount is not None:
        width = amount / maximum * 100 if maximum else 0
        track = 'ca-track ca-positive' if amount > 0 else 'ca-track'
        fill_motion = (
            f' data-bmt-stage-bar data-bmt-visual-key="{escape(group["key"], quote=True)}:{kind}" '
            f'data-bmt-geometry="{amount}|{width:.4f}"'
            if amount > 0 else ''
        )
        bar = (f'<span class="{track}" aria-hidden="true">'
               f'<span class="ca-fill" style="width:{width:f}%"{fill_motion}></span></span>')
    return (f'<td role="cell" class="ca-metric ca-{kind}">'
            f'<span class="ca-mobile-label" aria-hidden="true">{label}</span>'
            f'<div class="ca-amount"><{value_tag} class="ca-value" title="{rupiah(amount)}">'
            f'<span aria-hidden="true">{_amount(amount)}</span><span class="ca-visually-hidden">{rupiah(amount)}</span>'
            f'</{value_tag}><small>{contribution}</small></div>{bar}</td>')


def _metric_header(col_key, label, active_metric, sort_dir):
    active = active_metric == col_key
    aria_sort = ('ascending' if sort_dir == 'asc' else 'descending') if active else 'none'
    arrow = ('↑' if sort_dir == 'asc' else '↓') if active else '↕'
    cls = 'ca-sortable ca-col-sorted' if active else 'ca-sortable'
    dir_hint = 'terkecil ke terbesar' if sort_dir == 'asc' else 'terbesar ke terkecil'
    tip = (
        f'Diurutkan menurut {label.lower()} ({dir_hint}). Klik lagi untuk membalik urutan.'
        if active else f'Klik untuk mengurutkan menurut {label.lower()} dari terbesar ke terkecil.'
    )
    return (
        f'<th scope="col" role="columnheader" class="{cls}" data-sort-col="{col_key}" '
        f'tabindex="0" aria-sort="{aria_sort}" title="{escape(tip, quote=True)}">'
        f'<span class="ca-th-inner"><span>{label}</span>'
        f'<span class="ca-sort-arrow" aria-hidden="true">{arrow}</span></span></th>'
    )


def ranked_groups(result, dimension, sort_metric='arrears', sort_dir='desc'):
    primary = 'overdue_principal' if sort_metric == 'arrears' else 'outstanding_principal'
    secondary = 'outstanding_principal' if primary == 'overdue_principal' else 'overdue_principal'
    sign = 1 if sort_dir == 'asc' else -1
    return sorted(result['dimensions'][dimension], key=lambda group: (
        group[primary] is None, sign * (group[primary] or 0),
        group[secondary] is None, -(group[secondary] or 0),
        group['label'].casefold(), group['key'],
    ))


def ranking_html(result, dimension, sort_metric='arrears', sort_dir='desc'):
    groups = ranked_groups(result, dimension, sort_metric, sort_dir)
    if not groups:
        return ''
    totals = result['totals']
    maxima = {field: max((g[field] for g in groups if g[field] is not None), default=None)
              for field, *_ in METRICS}
    outstanding_leader = next(
        (g for g in ranked_groups(result, dimension, 'outstanding', 'desc')
         if g['outstanding_principal'] == maxima['outstanding_principal']),
        groups[0],
    )
    arrears_leader = next(
        (g for g in ranked_groups(result, dimension, 'arrears', 'desc')
         if g['overdue_principal'] == maxima['overdue_principal']),
        groups[0],
    )
    finding = escape(_finding(totals, outstanding_leader, arrears_leader))

    rows = []
    for group in groups:
        cells = ''.join(_metric_cell(group, metric, maxima[metric[0]], totals[metric[0]]) for metric in METRICS)
        out_val = group['outstanding_principal']
        arr_val = group['overdue_principal']
        rows.append(
            f'<tr role="row" class="ca-row" data-group="{escape(group["key"], quote=True)}" '
            f'data-count="{group["contracts"]}" '
            f'data-out-null="{"1" if out_val is None else "0"}" data-out-cents="{_sort_cents(out_val)}" '
            f'data-arr-null="{"1" if arr_val is None else "0"}" data-arr-cents="{_sort_cents(arr_val)}" '
            f'data-label-key="{escape(group["label"].casefold(), quote=True)}">'
            f'<th scope="row" role="rowheader" class="ca-label"><strong>{escape(group["label"])}</strong>'
            f'<small>{number(group["contracts"])} kontrak</small></th>{cells}</tr>'
        )

    subject, column = DIMENSION_HEADINGS[dimension]
    out_head = _metric_header('outstanding', 'Sisa pokok', sort_metric, sort_dir)
    arr_head = _metric_header('arrears', 'Tunggakan pokok', sort_metric, sort_dir)
    attributes = stage_attributes(dict(result, group_by=dimension, metric=f'ranking-{sort_metric}-{sort_dir}'),
                                  'Konsentrasi Portofolio', f'concentration-{dimension}-ranking')
    return f"""<section class="ca-panel ca-ranking" data-dimension="{dimension}" data-sort-metric="{sort_metric}" data-sort-dir="{sort_dir}" data-bmt-stage-enter
                       {attributes} aria-labelledby="ca-ranking-title">
      <h2 id="ca-ranking-title">Peringkat sisa pokok dan tunggakan per {subject}</h2>
      <p class="ca-finding">{finding}</p>
      <table role="table" aria-labelledby="ca-ranking-title">
        <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">{column}</th>
        {out_head}
        {arr_head}</tr></thead>
        <tbody role="rowgroup">{''.join(rows)}</tbody>
      </table>
    </section>"""


def open_monitoring(result,dimension):
    page_guard('executive')
    # Read latest widget state in the callback, never a previously rendered option.
    key=st.session_state.get('concentration_selected_group')
    if not any(g['key']==key for g in result['dimensions'][dimension]):return
    from src.ui.executive.monitoring import mark_monitor_drilldown,reset_monitor
    reset_monitor()
    for field,value in zip(MONITOR_FILTERS,(result['filters']['marketing_id'],result['filters']['sector_id'])):st.session_state[field]=value
    if dimension=='sector' and isinstance(key,str) and key.isdecimal():
        st.session_state[MONITOR_FILTERS[1]]=int(key)
    elif dimension=='nominal':
        st.session_state['monitor_nominal']=key
    st.session_state['monitor_scope']='Semua Pembiayaan'
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
    st.session_state['monitor_concentration']=dict(dimension=dimension,key=key)
    mark_monitor_drilldown()
    st.switch_page(ROOT/'pages/executive/monitoring.py')


def render(result):
    st.html(summary_html(result))
    if result['status']=='empty_selection':
        st.info('Tidak ada pembiayaan pada cakupan filter ini. Ubah pilihan atau reset filter.')
        return
    for name in ('outstanding','arrears'):
        n=result['totals']['invalid_'+name+'_records']
        if n:st.warning(number(n)+' record memiliki '+('sisa pokok' if name=='outstanding' else 'tunggakan')+' tidak tersedia/tidak valid. Total terkait ditampilkan —; nilai kosong tidak dianggap nol.')
    tabs=st.tabs(list(DIMENSIONS.values()),key='concentration_analysis_tab',on_change='rerun')
    for tab,dimension in zip(tabs,DIMENSIONS):
        if not tab.open:continue
        with tab:
            if dimension=='tenor':
                st.info('Satuan tenor belum dikonfirmasi. Kelompok memakai angka tenor dan kode periode sumber.')
            elif dimension=='nominal':
                st.caption('Kelompok nominal memakai pokok awal. Nilai kosong atau tidak valid masuk kelompok Tidak diketahui.')
            st.html(ranking_html(result,dimension))
            _SORT_BINDER(data={'dimension': dimension, 'scope': motion_scope(result)}, key=f'ca_sort_{dimension}')
            groups=ranked_groups(result,dimension);labels={g['key']:g['label'] for g in groups}
            if st.session_state.get('concentration_selected_group') not in labels:
                # Explicit replacement also updates the live native widget.
                # Deleting the key alone leaves its old frontend value alive
                # when a filter removes that group on the same page.
                st.session_state['concentration_selected_group']=next(iter(labels))
            with st.container(key='concentration_drilldown',border=True,horizontal=True,vertical_alignment='bottom'):
                st.selectbox('Kelompok untuk diperiksa',list(labels),format_func=labels.get,key='concentration_selected_group')
                st.button('Lihat pembiayaan',on_click=open_monitoring,args=(result,dimension),type='primary')
