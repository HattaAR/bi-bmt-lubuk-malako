"""Decision-focused published snapshot presentation; no SQL or KPI formulas."""
from decimal import Decimal
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.ui.executive.chart_svg import ring_image
from src.ui.executive.layout import CATEGORIES,MONITOR_FILTERS,modern_shell_css
from src.ui.executive.motion import stage_attributes,number_markup,percent_markup
from src.ui.shared.assets import asset_text
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number,rupiah,compact_rupiah,percent

NPF_REFERENCE = Decimal('5.00')


def load_styles():
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/portfolio_summary.css')+'</style>')


def _scope(result,identity):
    return stage_attributes(result,'Ringkasan Portofolio',identity,mode='home')


def kpi_html(result):
    k=result['kpis']
    ratio = result['overdue_share_percent']
    notes = {
        'overdue_principal': f'{percent(ratio)} dari sisa pokok' if ratio is not None else 'Rasio dari sisa pokok belum tersedia',
    }
    specs=(('Kontrak aktif','active_contracts',number),
        ('Sisa pokok pembiayaan','outstanding_principal',compact_rupiah),
        ('Tunggakan pokok','overdue_principal',compact_rupiah))
    rows=[]
    for label,key,formatter in specs:
        value=k[key];final=formatter(value)
        if value is None:markup='—'
        elif key=='active_contracts':markup=number_markup(value,final,places=0)
        else:
            scale=next((d for d in (Decimal('1e12'),Decimal('1e9'),Decimal('1e6')) if value>=d),Decimal(1))
            suffix={Decimal('1e12'):' triliun',Decimal('1e9'):' miliar',Decimal('1e6'):' juta'}.get(scale,'')
            markup=number_markup(value,final,scale=scale,prefix='Rp',suffix=suffix)
        exact=rupiah(value) if key in ('outstanding_principal','overdue_principal') else final
        context = f'<small class="ps-kpi-note">{notes[key]}</small>' if key in notes else ''
        rows.append('<article class="bmt-kpi ps-kpi" tabindex="0" title="'+escape(exact,quote=True)+'">'
            '<span>'+label+'</span><strong>'+markup+'</strong>'+context+'</article>')
    return '<section class="ps-kpis" '+_scope(result,'summary-kpis')+' aria-label="KPI pembiayaan aktif">'+''.join(rows)+'</section>'


def charts_html(result):
    kpis = result['kpis']
    composition = result['composition']
    metrics = (
        ('contracts', 'contract_share_percent', number(kpis['active_contracts']) + ' kontrak'),
        ('outstanding_principal', 'outstanding_share_percent', rupiah(kpis['outstanding_principal'])),
    )
    rows, segments = [], []
    for row in composition:
        code = row['code']
        if code == 'UNKNOWN' and not row['contracts']:
            continue
        label, color = CATEGORIES.get(code, CATEGORIES['UNKNOWN'])
        segments.append((code, color, row['outstanding_share_percent']))
        cells = []
        for field, share, total in metrics:
            value, percentage = row[field], row[share]
            is_count = field == 'contracts'
            exact = number(value) + ' kontrak' if is_count else rupiah(value)
            shown = number(value) if is_count else compact_rupiah(value, include_thousands=True)
            caption = f'{percent(percentage)} dari total {total}' if percentage is not None else 'porsi tidak tersedia'
            tip = escape(f'{label}: {exact}. {caption}.', quote=True)
            cells.append(
                f'<td class="ps-metric" tabindex="0" data-metric="{field}" data-value="{value}" title="{tip}" aria-label="{tip}">'
                f'<div class="ps-metric-value"><strong>{shown}</strong><small>{percent(percentage)}</small></div></td>'
            )
        rows.append(
            f'<tr data-category="{escape(code)}"><th scope="row"><span class="ps-category">'
            f'<i style="background:{color}" aria-hidden="true"></i>{escape(label)}</span></th>{"".join(cells)}</tr>'
        )
    guide = 'Irisan donat menunjukkan porsi sisa pokok. Daftar merinci jumlah kontrak dan nominal tiap kolektibilitas.'
    if not kpis['active_contracts']:
        guide = 'Tidak ada kontrak dalam filter ini.'
    elif not kpis['outstanding_principal']:
        guide = 'Total sisa pokok nol. Persentase nominal tidak tersedia.'
    npf = kpis['npf_percent']
    reference = f'<div class="ps-composition-ref"><span>Acuan umum NPF ≤ {percent(NPF_REFERENCE)}</span>'
    if npf is not None:
        status, status_label = ('within', 'Dalam acuan') if npf <= NPF_REFERENCE else ('above', 'Di atas acuan')
        reference += (f'<span class="ps-reference ps-reference-{status}" '
                      f'title="Status memakai NPF sebelum pembulatan.">{status_label}</span>')
    reference += '</div>'
    numerator_context = ''
    if kpis['active_contracts'] and not result.get('unknown_collectibility_contracts') and npf is not None:
        problem = [row for row in composition if row['code'] in ('KL', 'D', 'M')]
        npf_contracts = sum(row['contracts'] for row in problem)
        contract_share = sum((row['contract_share_percent'] or Decimal(0)) for row in problem)
        npf_outstanding = sum((row['outstanding_principal'] for row in problem), Decimal(0))
        shown_outstanding = compact_rupiah(npf_outstanding, include_thousands=True)
        exact_outstanding = rupiah(npf_outstanding)
        tip = escape(
            f'Pembilang NPF (KL/D/M): {number(npf_contracts)} kontrak '
            f'({percent(contract_share)} dari {number(kpis["active_contracts"])} kontrak), '
            f'sisa pokok {exact_outstanding}.',
            quote=True,
        )
        numerator_context = (
            f'<div class="ps-ring-context" tabindex="0" title="{tip}" aria-label="{tip}">'
            f'KL/D/M: <strong>{number(npf_contracts)} kontrak</strong> ({percent(contract_share)}) · '
            f'<strong>{shown_outstanding}</strong></div>'
        )
    entry = ' data-bmt-stage-enter' if kpis['active_contracts'] else ''
    center = percent(npf) if npf is not None else 'T/A'
    ring = (
        f'<div class="ps-ring-col">'
        f'<div class="ps-ring">{ring_image(segments, "ps-donut")}'
        f'<div class="ps-ring-label"><strong>{center}</strong><span>NPF (KL/D/M)</span></div></div>'
        f'{numerator_context}</div>'
    )
    return (
        f'<section {_scope(result, "summary-composition")}{entry} class="ps-composition" aria-labelledby="ps-composition-title">'
        '<div class="ps-composition-heading"><h2 id="ps-composition-title">Komposisi kolektibilitas</h2>'
        f'{reference}</div><p class="ps-guide">{guide}</p><div class="ps-composition-body">{ring}'
        '<table class="ps-comparison" aria-labelledby="ps-composition-title">'
        '<thead><tr><th scope="col">Kolektibilitas</th><th scope="col">Jumlah kontrak</th>'
        f'<th scope="col">Sisa pokok</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'
    )


def open_monitoring(result,kind):
    page_guard('executive')
    categories = {'arrears': 'L', 'npf': 'NPF', 'unknown_arrears': 'UNKNOWN', 'review': None}
    if kind not in categories or not result.get('publication'):return
    from src.ui.executive.monitoring import reset_monitor
    selected=result['filters'].copy()
    reset_monitor()
    st.session_state[MONITOR_FILTERS[0]]=selected['marketing_id']
    st.session_state[MONITOR_FILTERS[1]]=selected['sector_id']
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
    if kind in ('arrears', 'unknown_arrears'):
        st.session_state['monitor_condition']='arrears'
    st.session_state['monitor_category'] = categories[kind]
    st.switch_page(ROOT/'pages/executive/monitoring.py')


def focus(result):
    review=result['context']['review']
    arrears = {row['code']: row['contracts_with_arrears'] for row in result['composition']}
    specs = [
        (arrears['L'], 'kontrak Lancar yang menunggak', 'Lihat kontrak Lancar menunggak', 'arrears'),
        (result['npf_contracts'], 'kontrak KL/D/M', 'Lihat kontrak KL/D/M', 'npf'),
    ]
    if arrears['UNKNOWN']:
        specs.append((arrears['UNKNOWN'], 'kontrak menunggak dengan kolektibilitas tidak dikenali',
                      'Lihat kolektibilitas tidak dikenali', 'unknown_arrears'))
    specs.append((review['total'], 'kontrak unik Perlu Ditinjau', 'Buka seluruh Perlu Ditinjau', 'review'))
    with st.container(key='summary_focus',border=True):
        st.subheader('Fokus pemeriksaan')
        for column,(count,label,action,kind) in zip(st.columns(len(specs)),specs):
            with column:
                st.markdown('**'+number(count)+'** '+label)
                st.button(action,key='summary_monitor_'+kind,type='tertiary',on_click=open_monitoring,args=(result,kind))


def source_detail(result):
    with st.expander('Detail sumber laporan',key='summary_source_detail',on_change='rerun') as detail:
        if detail.open:
            p=result['publication']
            st.json(dict(publication_id=p['publication_id'],dataset_id=p['dataset_version_id'],
                dictionary_id=p['reference_dataset_version_id'],sources=result['context']['sources'],
                validation_summary=result['context']['findings']))
