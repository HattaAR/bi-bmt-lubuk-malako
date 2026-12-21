"""Maturity presentation over one read-only service result; no business query."""
from decimal import Decimal
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.services.maturity import RANGES
from src.ui.executive.layout import MONITOR_FILTERS,CATEGORIES,kpi_rupiah_html,modern_shell_css
from src.ui.shared.formatters import number,rupiah,compact_rupiah,percent
from src.ui.shared.paths import ROOT
from src.ui.shared.assets import asset_text
from src.ui.executive.motion import number_markup,stage_attributes

DEFAULT_OVERDUE_TITLE = 'Kolektibilitas kontrak yang sudah lewat jatuh tempo'
PANEL_TITLES = {
    'overdue': 'Kolektibilitas — Lewat jatuh tempo',
    'due': 'Kolektibilitas — Jatuh tempo pada tanggal laporan',
    'next30': 'Kolektibilitas — Akan jatuh tempo 1–30 hari',
    'next60': 'Kolektibilitas — Akan jatuh tempo 31–60 hari',
    'next90': 'Kolektibilitas — Akan jatuh tempo 61–90 hari',
    'later': 'Kolektibilitas — Akan jatuh tempo >90 hari',
}
AGING_TO_MAIN = {key: 'overdue' for key in ('late_30', 'late_60', 'late_90', 'late_180', 'late_365', 'late_more')}
CATEGORY_ORDER = ('L', 'KL', 'D', 'M')

_CHARTS = st.components.v2.component(
    'maturity_charts',
    html='<div class="mt-charts-mount"></div>',
    js=(ROOT / 'assets/js/maturity_charts.js').read_text(encoding='utf-8'),
    isolate_styles=False,
)


def load_styles():
    shell=modern_shell_css().replace('.st-key-home_redesign','.st-key-executive_maturity')
    st.html('<style>'+shell+asset_text(ROOT/'assets/css/maturity.css')+'</style>')


def kpis_html(result):
    by_key={g['key']:g for g in result['groups']};cards=[]
    for key in ('overdue','due','next30'):
        g=by_key.get(key)
        motion=' data-bmt-stage-card data-bmt-visual-key="'+key+'"' if g is not None else ''
        exact='—' if g is None else rupiah(g['outstanding_principal'])
        if g is None:
            contracts_shown='—'
            shown='—'
        else:
            contracts_shown=number_markup(g['contracts'],number(g['contracts'])+' kontrak',places=0,suffix=' kontrak')
            shown=number_markup(g['outstanding_principal'],exact,prefix='Rp',places=2,muted_decimals=True)
        cards.append('<article'+motion+'><span>'+RANGES[key][0]+'</span><strong>'+contracts_shown+
            f'</strong><b title="Sisa pokok {escape(exact, quote=True)}">Sisa pokok {shown}</b></article>')
    attributes=stage_attributes(result,'Jatuh Tempo Pembiayaan','maturity-kpis') if by_key else ''
    return '<section class="mt-kpis" '+attributes+' aria-label="Ringkasan jatuh tempo">'+''.join(cards)+'</section>'


def _scale_percent(value,maximum):
    return Decimal(100)*value/maximum if maximum>0 else Decimal(0)


def _visible_groups(groups):
    return [g for g in groups if g['key'] != 'due' or g['contracts']]


def _resolve_active_group(visible_groups, active_group):
    if active_group is None:
        return None
    keys = [g['key'] for g in visible_groups]
    return active_group if active_group in keys else None


def _maturity_columns(groups, active_group=None):
    labels = {
        'overdue': 'Lewat jatuh tempo', 'due': 'Tepat tanggal laporan', 'next30': '1–30 hari',
        'next60': '31–60 hari', 'next90': '61–90 hari', 'later': '>90 hari',
    }
    visible = _visible_groups(groups)
    resolved = _resolve_active_group(visible, active_group)
    maximum = max(g['outstanding_principal'] for g in groups)
    columns = []
    for group in visible:
        key = group['key']
        count = group['contracts']
        amount = group['outstanding_principal']
        contracts = number(count) + ' kontrak'
        tip = escape(f'{group["label"]}: {contracts}. Sisa pokok {rupiah(amount)}. Klik untuk rincian kolektibilitas.', quote=True)
        height = _scale_percent(amount, maximum)
        active = resolved is not None and key == resolved
        cls = 'mt-column is-active' if active else 'mt-column'
        pressed = 'true' if active else 'false'
        bar_motion = (
            f' data-bmt-stage-col data-bmt-visual-key="{key}" data-bmt-geometry="{amount}|{height}"'
            if amount > 0 else ''
        )
        columns.append(
            f'<li class="{cls}" data-group="{key}" data-count="{count}" data-amount="{amount}" '
            f'role="button" tabindex="0" aria-pressed="{pressed}" aria-controls="mt-detail-panel" '
            f'title="{tip}" aria-label="{tip}">'
            f'<div class="mt-column-plot"><div class="mt-column-bar" style="--mt-height:{height}%"{bar_motion}>'
            f'<div class="mt-column-value"><strong>{compact_rupiah(amount, include_thousands=True)}</strong>'
            f'<small>{contracts}</small></div>'
            f'</div></div><span class="mt-column-label">{escape(labels[key])}</span></li>'
        )
    ticks = ''.join(f'<span>{label}</span>' for label in (
        (compact_rupiah(maximum, include_thousands=True),
         compact_rupiah(maximum / 2, include_thousands=True), 'Rp0') if maximum else ('Rp0',)
    ))
    series_cls = 'mt-column-series has-selection' if resolved is not None else 'mt-column-series'
    return (
        '<small class="mt-scroll-hint">Geser grafik untuk melihat semua kelompok.</small>'
        '<div class="mt-column-scroll" role="region" tabindex="0" aria-labelledby="mt-distribution-title">'
        f'<div class="mt-column-chart"><div class="mt-column-axis" aria-hidden="true">{ticks}</div>'
        f'<ol class="{series_cls}">{"".join(columns)}</ol></div></div>'
    )


def _overdue_panel_body(result, group):
    if group['contracts'] == 0:
        return '<div class="mt-empty-panel">Tidak ada kontrak yang sudah lewat jatuh tempo pada cakupan filter ini.</div>'
    maximum = max((g['outstanding_principal'] for g in result['aging']), default=Decimal(0))
    rows = []
    for g in result['aging']:
        parts = []
        for code, c in g['categories'].items():
            if c['outstanding_principal'] <= 0:
                continue
            label, color = CATEGORIES[code]
            share = c['outstanding_principal'] / g['outstanding_principal'] * 100
            tip = (
                f"{label}: {number(c['contracts'])} kontrak; {rupiah(c['outstanding_principal'])}; "
                f"{percent(share)} dari sisa pokok kelompok {g['label']}."
            )
            parts.append(
                f'<i tabindex="0" aria-label="{escape(tip, quote=True)}" title="{escape(tip, quote=True)}" '
                f'data-category="{code}" style="width:{_scale_percent(c["outstanding_principal"], maximum)}%;background:{color}"></i>'
            )
        rows.append(
            f'<div class="mt-row" data-aging="{g["key"]}"><div class="mt-row-caption">'
            f'<span>{escape(g["label"])}</span>'
            f'<b>{number(g["contracts"])} kontrak · {compact_rupiah(g["outstanding_principal"])}</b></div>'
            f'<div class="mt-track mt-stack" data-bmt-stage-bar data-bmt-visual-key="{g["key"]}" '
            f'data-bmt-geometry="{g["outstanding_principal"]}|{maximum}|{escape(str(g["categories"]), quote=True)}">'
            f'{"".join(parts)}</div></div>'
        )
    legend = ''.join(f'<span><i style="background:{color}"></i>{label}</span>' for label, color in CATEGORIES.values())
    return (
        f'<div class="mt-legend">{legend}</div>'
        + ''.join(rows)
        + f'<div class="mt-axis"><span>Rp0</span><span>{compact_rupiah(maximum)}</span></div>'
    )


def _category_panel_body(group):
    if group['contracts'] == 0:
        return '<div class="mt-empty-panel">Tidak ada kontrak jatuh tempo pada kelompok ini dalam cakupan filter saat ini.</div>'
    unknown_count = group['categories']['UNKNOWN']['contracts']
    codes = CATEGORY_ORDER + (('UNKNOWN',) if unknown_count > 0 else ())
    total = group['outstanding_principal']
    maximum = max((group['categories'][code]['outstanding_principal'] for code in codes), default=Decimal(0))
    rows = []
    for code in codes:
        c = group['categories'][code]
        label, color = CATEGORIES[code]
        amount = c['outstanding_principal']
        share = (amount / total * 100) if total > 0 else Decimal(0)
        width = _scale_percent(amount, maximum)
        tip = (
            f"{label}: {number(c['contracts'])} kontrak; {rupiah(amount)}; "
            f"{percent(share)} dari sisa pokok kelompok {group['label']}."
        )
        bar = (
            f'<i tabindex="0" aria-label="{escape(tip, quote=True)}" title="{escape(tip, quote=True)}" '
            f'data-category="{code}" style="width:{width}%;background:{color}"></i>'
            if amount > 0 else ''
        )
        rows.append(
            f'<div class="mt-row mt-category-row" data-category-row="{code}">'
            f'<div class="mt-row-caption">'
            f'<span class="mt-cat-label"><i class="mt-cat-dot" style="background:{color}"></i>{escape(label)}</span>'
            f'<b>{number(c["contracts"])} kontrak · {compact_rupiah(amount, include_thousands=True)} '
            f'<small class="mt-row-share">({percent(share)})</small></b></div>'
            f'<div class="mt-track">{bar}</div></div>'
        )
    return (
        f'<div class="mt-panel-sub">Total sisa pokok: <strong>{compact_rupiah(total, include_thousands=True)}</strong></div>'
        + ''.join(rows)
        + f'<div class="mt-axis"><span>Rp0</span><span>{compact_rupiah(maximum, include_thousands=True)}</span></div>'
    )


def charts_html(result, active_group=None):
    if not result['groups']:
        return ''
    visible = _visible_groups(result['groups'])
    resolved = _resolve_active_group(visible, active_group)
    visible_keys = [g['key'] for g in visible]
    panel_target = resolved if resolved is not None else ('overdue' if 'overdue' in visible_keys else visible_keys[0])
    views = []
    for g in visible:
        key = g['key']
        if key == 'overdue':
            title = PANEL_TITLES['overdue'] if resolved == 'overdue' else DEFAULT_OVERDUE_TITLE
            title_attrs = (
                f' data-default-title="{escape(DEFAULT_OVERDUE_TITLE, quote=True)}"'
                f' data-active-title="{escape(PANEL_TITLES["overdue"], quote=True)}"'
            )
        else:
            title = PANEL_TITLES.get(key, f'Kolektibilitas — {g["label"]}')
            title_attrs = ''
        body = _overdue_panel_body(result, g) if key == 'overdue' else _category_panel_body(g)
        hidden_attr = '' if key == panel_target else ' hidden'
        views.append(
            f'<div class="mt-panel-view" data-panel-group="{key}"{title_attrs}{hidden_attr}>'
            f'<div class="mt-panel-head"><h2>{escape(title)}</h2>'
            f'<span class="mt-panel-count">{number(g["contracts"])} kontrak</span></div>'
            f'{body}</div>'
        )
    return (
        '<section class="mt-chart-grid">'
        '<article class="mt-panel" data-bmt-stage-enter '
        + stage_attributes(result, 'Jatuh Tempo Pembiayaan', 'maturity-distribution')
        + '>'
        '<div class="mt-panel-head mt-left-head">'
        '<h2 id="mt-distribution-title">Sisa pokok menurut jatuh tempo</h2>'
        '<span class="mt-click-hint">Klik batang untuk melihat rincian kolektibilitas</span>'
        '</div>'
        + _maturity_columns(result['groups'], active_group=resolved)
        + '</article>'
        '<article class="mt-panel mt-detail-panel" id="mt-detail-panel" aria-live="polite" data-bmt-stage-enter '
        + stage_attributes(result, 'Jatuh Tempo Pembiayaan', 'maturity-aging')
        + '>'
        + ''.join(views)
        + '</article></section>'
    )


def reset_maturity_selection():
    st.session_state['maturity_active_group'] = None
    st.session_state['maturity_selected_group'] = 'overdue'
    st.session_state['maturity_chart_sync_group'] = None
    st.session_state['maturity_chart_reset'] = st.session_state.get('maturity_chart_reset', 0) + 1


def sync_from_dropdown():
    selected = st.session_state.get('maturity_selected_group')
    target = AGING_TO_MAIN.get(selected, selected)
    if target in PANEL_TITLES:
        st.session_state['maturity_active_group'] = target
        st.session_state['maturity_chart_sync_group'] = target
        st.session_state['maturity_chart_sync_token'] = st.session_state.get('maturity_chart_sync_token', 0) + 1


def _sync_from_chart():
    payload = st.session_state.get('maturity_charts')
    selected = getattr(payload, 'selected', None)
    if selected is None and isinstance(payload, dict):
        selected = payload.get('selected')
    if selected in PANEL_TITLES:
        st.session_state['maturity_active_group'] = selected
        st.session_state['maturity_selected_group'] = selected
    elif selected == '':
        st.session_state['maturity_active_group'] = None
        st.session_state['maturity_selected_group'] = 'overdue'


def render_charts(result):
    html = charts_html(result)
    if not html:
        return
    pub = result.get('publication') or {}
    filters = result.get('filters') or {}
    scope = f"{pub.get('publication_id')}|{filters.get('marketing_id')}|{filters.get('sector_id')}"
    raw_active = st.session_state.get('maturity_active_group')
    initial_group = raw_active if raw_active in PANEL_TITLES else None
    _CHARTS(
        data={
            'html': html,
            'scope': scope,
            'reset': st.session_state.get('maturity_chart_reset', 0),
            'defaultGroup': None,
            'initialGroup': initial_group,
            'syncToken': st.session_state.get('maturity_chart_sync_token', 0),
            'syncGroup': st.session_state.get('maturity_chart_sync_group'),
        },
        key='maturity_charts',
        on_selected_change=_sync_from_chart,
    )


def open_monitoring(result,key=None):
    page_guard('executive')
    if key is None:key=st.session_state.get('maturity_selected_group')
    if key not in RANGES or result.get('status') not in {'available','empty_selection','no_eligible_records'}:return
    from src.ui.executive.monitoring import mark_monitor_drilldown,reset_monitor
    reset_monitor()
    for k,v in zip(MONITOR_FILTERS,(result['filters']['marketing_id'],result['filters']['sector_id'])):st.session_state[k]=v
    st.session_state['monitor_scope']='Semua Pembiayaan'
    st.session_state['monitor_maturity']=key
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
    mark_monitor_drilldown()
    st.switch_page(ROOT/'pages/executive/monitoring.py')


def coverage(result):
    c=result['coverage']
    if not c or c['analyzed_records']==c['source_records']:return
    exclusions=[]
    if c['excluded_date_records']:
        reasons={'maturity_missing_or_invalid':'tanggal jatuh tempo kosong atau tidak valid',
                 'realization_missing_or_invalid':'tanggal realisasi kosong atau tidak valid',
                 'maturity_before_realization':'jatuh tempo sebelum realisasi'}
        details=result['exclusions']
        reason=reasons[next(iter(details))] if len(details)==1 else 'tanggal tidak layak ('+', '.join(
            f'{reasons[key]}: {number(count)}' for key,count in details.items())+')'
        exclusions.append(f"{number(c['excluded_date_records'])} kontrak dengan sisa pokok "
                          f"{rupiah(c['excluded_date_outstanding'])} tidak disertakan karena {reason}")
    if c['zero_outstanding_records']:
        exclusions.append(f"{number(c['zero_outstanding_records'])} kontrak dengan sisa pokok nol")
    if c['invalid_outstanding_records']:
        exclusions.append(f"{number(c['invalid_outstanding_records'])} kontrak dengan sisa pokok tidak tersedia atau tidak valid")
    st.caption(f"{number(c['analyzed_records'])} dari {number(c['source_records'])} kontrak dianalisis · "
               +' · '.join(exclusions)+'.')
