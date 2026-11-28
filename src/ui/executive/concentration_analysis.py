"""Concentration decision page: rank groups by recorded principal arrears."""
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.services.concentration_groups import DIMENSIONS
from src.ui.executive.layout import CONCENTRATION_FILTERS,MONITOR_FILTERS,filters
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


def controls(context):
    # Keep unknown source labels selectable without a blank dropdown entry.
    display=dict(context,**{key:[dict(row,label=row['label'] or 'Tidak diketahui') for row in context[key]] for key in ('marketing','sectors')})
    filters(display, CONCENTRATION_FILTERS)


def summary_html(result):
    t=result['totals']
    empty=(' data-bmt-stage-empty '+stage_attributes(result,'Konsentrasi Portofolio','concentration-empty')) if result['status']=='empty_selection' else ''
    return '<div class="ca-summary"'+empty+' data-concentration-scope="'+motion_scope(result)+'"><strong>'+number(t['contracts'])+' kontrak</strong><span>Sisa pokok <b>'+rupiah(t['outstanding_principal'])+'</b></span><span>Tunggakan pokok <b>'+rupiah(t['overdue_principal'])+'</b></span></div>'


def _amount(value):
    return 'Rp0' if value == 0 else compact_rupiah(value)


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
        bar = (f'<span class="{track}" aria-hidden="true">'
               f'<span class="ca-fill" style="width:{width:f}%"></span></span>')
    return (f'<td role="cell" class="ca-metric ca-{kind}">'
            f'<span class="ca-mobile-label" aria-hidden="true">{label}</span>'
            f'<div class="ca-amount"><{value_tag} class="ca-value" title="{rupiah(amount)}">'
            f'<span aria-hidden="true">{_amount(amount)}</span><span class="ca-visually-hidden">{rupiah(amount)}</span>'
            f'</{value_tag}><small>{contribution}</small></div>{bar}</td>')


def ranking_html(result, dimension):
    groups = sorted(result['dimensions'][dimension], key=lambda group: (
        group['overdue_principal'] is None, -(group['overdue_principal'] or 0),
        group['outstanding_principal'] is None, -(group['outstanding_principal'] or 0),
        group['label'].casefold(), group['key'],
    ))
    if not groups:
        return ''
    totals = result['totals']
    maxima = {field: max((g[field] for g in groups if g[field] is not None), default=None)
              for field, *_ in METRICS}
    outstanding_leader = next(g for g in groups if g['outstanding_principal'] == maxima['outstanding_principal'])
    finding = escape(_finding(totals, outstanding_leader, groups[0]))

    rows = []
    for group in groups:
        cells = ''.join(_metric_cell(group, metric, maxima[metric[0]], totals[metric[0]]) for metric in METRICS)
        rows.append(f'<tr role="row" class="ca-row" data-group="{escape(group["key"], quote=True)}" '
                    f'data-count="{group["contracts"]}">'
                    f'<th scope="row" role="rowheader" class="ca-label"><strong>{escape(group["label"])}</strong>'
                    f'<small>{number(group["contracts"])} kontrak</small></th>{cells}</tr>')

    subject, column = DIMENSION_HEADINGS[dimension]
    attributes = stage_attributes(dict(result, group_by=dimension, metric='ranking'),
                                  'Konsentrasi Portofolio', f'concentration-{dimension}-ranking')
    return f"""<section class="ca-panel ca-ranking" data-dimension="{dimension}" data-bmt-stage-enter
                       {attributes} aria-labelledby="ca-ranking-title">
      <h2 id="ca-ranking-title">Peringkat sisa pokok dan tunggakan per {subject}</h2>
      <p class="ca-finding">{finding}</p>
      <table role="table" aria-labelledby="ca-ranking-title">
        <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">{column}</th>
        <th scope="col" role="columnheader">Sisa pokok</th>
        <th scope="col" role="columnheader" aria-sort="descending">Tunggakan pokok <span aria-hidden="true">↓</span></th></tr></thead>
        <tbody role="rowgroup">{''.join(rows)}</tbody>
      </table>
    </section>"""


def open_monitoring(result,dimension):
    page_guard('executive')
    # Read latest widget state in the callback, never a previously rendered option.
    key=st.session_state.get('concentration_selected_group')
    if not any(g['key']==key for g in result['dimensions'][dimension]):return
    from src.ui.executive.monitoring import reset_monitor
    reset_monitor()
    for field,value in zip(MONITOR_FILTERS,(result['filters']['marketing_id'],result['filters']['sector_id'])):st.session_state[field]=value
    st.session_state['monitor_scope']='Semua Pembiayaan'
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
    st.session_state['monitor_concentration']=dict(dimension=dimension,key=key)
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
            groups=result['dimensions'][dimension];labels={g['key']:g['label'] for g in groups}
            if st.session_state.get('concentration_selected_group') not in labels:
                # Explicit replacement also updates the live native widget.
                # Deleting the key alone leaves its old frontend value alive
                # when a filter removes that group on the same page.
                st.session_state['concentration_selected_group']=next(iter(labels))
            with st.container(key='concentration_drilldown',horizontal=True,vertical_alignment='bottom'):
                st.selectbox('Kelompok untuk diperiksa',list(labels),format_func=labels.get,key='concentration_selected_group')
                st.button('Lihat pembiayaan',on_click=open_monitoring,args=(result,dimension),type='primary')
