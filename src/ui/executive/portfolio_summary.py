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
    return stage_attributes(result,'Ringkasan Portofolio',identity,mode='stage')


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
        card_motion = f' data-bmt-stage-card data-bmt-visual-key="{key}"' if value is not None else ''
        rows.append('<article class="bmt-kpi ps-kpi"'+card_motion+' tabindex="0" title="'+escape(exact,quote=True)+'">'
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
    total_outstanding = kpis['outstanding_principal']
    limit_label = f'Batas umum NPF {percent(NPF_REFERENCE)}'
    if npf is not None:
        status, status_label = ('within', 'Aman (≤ 5%)') if npf <= NPF_REFERENCE else ('above', 'Waspada (> 5%)')
        ring_badge = (
            f'<span class="ps-ring-badge ps-ring-badge-{status}" '
            f'title="Status memakai NPF sebelum pembulatan.">{escape(status_label)}</span>'
        )
        kldm_outstanding = kpis.get('npf_outstanding')
        if kldm_outstanding is None:
            kldm_outstanding = sum((row['outstanding_principal'] for row in composition if row['code'] in ('KL', 'D', 'M')), Decimal(0))
        batas_acuan = Decimal('0.05') * total_outstanding
        selisih_acuan = batas_acuan - kldm_outstanding
        if status == 'within':
            if selisih_acuan == 0:
                gap_text = 'Tepat di batas 5,00%'
                gap_tip = 'Sisa pokok KL/D/M tepat di batas 5,00%.'
            else:
                gap_text = f'Ruang aman: {compact_rupiah(selisih_acuan, include_thousands=True)}'
                gap_tip = f'Ruang aman: {rupiah(selisih_acuan)}.'
        else:
            excess = abs(selisih_acuan)
            gap_text = f'Melewati batas: {compact_rupiah(excess, include_thousands=True)}'
            gap_tip = f'Melewati batas: {rupiah(excess)}.'
        line1_tip = escape(
            f'{limit_label}: {rupiah(batas_acuan)} dari total sisa pokok {rupiah(total_outstanding)}. {gap_tip}',
            quote=True,
        )
        line2_tip = escape(f'Total sisa pokok KL/D/M: {rupiah(kldm_outstanding)}.', quote=True)
        ring_context = (
            f'<div class="ps-ring-context ps-ring-context-{status}">'
            f'<div class="ps-ring-ctx-row" tabindex="0" title="{line1_tip}" aria-label="{line1_tip}">'
            f'<span>{limit_label}</span>'
            f'<span class="ps-ring-ctx-sep" aria-hidden="true">·</span>'
            f'<strong class="ps-ring-gap ps-ring-gap-{status}">{gap_text}</strong>'
            f'</div>'
            f'<div class="ps-ring-ctx-row" tabindex="0" title="{line2_tip}" aria-label="{line2_tip}">'
            f'<span>Total sisa pokok KL/D/M: <strong>{compact_rupiah(kldm_outstanding, include_thousands=True)}</strong></span>'
            f'</div>'
            f'</div>'
        )
    else:
        ring_badge = ''
        ring_context = (
            f'<div class="ps-ring-context ps-ring-context-unavailable">'
            f'<div class="ps-ring-ctx-row"><span>{limit_label}</span></div>'
            f'<div class="ps-ring-ctx-row"><span>Status batas belum tersedia untuk cakupan ini</span></div>'
            f'</div>'
        )
    entry = ' data-bmt-stage-enter' if kpis['active_contracts'] else ''
    donut_motion = ' data-bmt-quality-donut' if kpis['active_contracts'] and kpis['outstanding_principal'] else ''
    center = percent_markup(npf, percent(npf)) if npf is not None else 'T/A'
    ring = (
        f'<div class="ps-ring-col">'
        f'<div class="ps-ring"{donut_motion}>{ring_image(segments, "ps-donut")}'
        f'<div class="ps-ring-label"><strong>{center}</strong><span>NPF (KL/D/M)</span>{ring_badge}</div></div>'
        f'{ring_context}</div>'
    )
    return (
        f'<section {_scope(result, "summary-composition")}{entry} class="ps-composition" aria-labelledby="ps-composition-title">'
        '<h2 id="ps-composition-title">Komposisi kolektibilitas</h2>'
        f'<p class="ps-guide">{guide}</p><div class="ps-composition-body">{ring}'
        '<table class="ps-comparison" aria-labelledby="ps-composition-title">'
        '<thead><tr><th scope="col">Kolektibilitas</th><th scope="col">Jumlah kontrak</th>'
        f'<th scope="col">Sisa pokok</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'
    )


def open_monitoring(result,kind):
    page_guard('executive')
    categories = {'arrears': 'L', 'npf': 'NPF', 'unknown_arrears': 'UNKNOWN', 'review': None}
    if kind not in categories or not result.get('publication'):return
    from src.ui.executive.monitoring import mark_monitor_drilldown,reset_monitor
    selected=result['filters'].copy()
    reset_monitor()
    st.session_state[MONITOR_FILTERS[0]]=selected['marketing_id']
    st.session_state[MONITOR_FILTERS[1]]=selected['sector_id']
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
    if kind in ('arrears', 'unknown_arrears'):
        st.session_state['monitor_condition']='arrears'
    st.session_state['monitor_category'] = categories[kind]
    mark_monitor_drilldown()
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
