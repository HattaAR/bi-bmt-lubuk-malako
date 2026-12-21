"""Native monitoring controls and scoped table/detail from referensi desain UI."""
from datetime import date
from html import escape
import streamlit as st
from src.services.concentration_groups import NOMINAL_LABELS
from src.services.maturity import STATUS_FILTERS, confirmed_position
from src.services.review_criteria import REVIEW_CATEGORIES
from src.services.segmentation import SEGMENT_KEYS
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import MONITOR_FILTERS, CATEGORIES, filter_args, dimension_filter, reset_filters,modern_shell_css
from src.ui.shared.formatters import number, rupiah, compact_rupiah, percent
from src.ui.shared.assets import asset_text
from src.ui.shared.header import calendar_date
from src.ui.executive.motion import compact_rupiah_markup,scope_attributes,motion_scope,stage_attributes
from src.auth.ui import page_guard

SCOPES={'Perlu Ditinjau':'review','Semua Pembiayaan':'all'}
SORTS={'arrears_desc':'Tunggakan pokok terbesar','outstanding_desc':'Sisa pokok terbesar','maturity_asc':'Tanggal jatuh tempo paling awal','maturity_desc':'Tanggal jatuh tempo paling akhir'}
CONDITIONS={'all':'Semua','arrears':'Memiliki tunggakan pokok','no_arrears':'Tanpa tunggakan pokok'}
PROFILE_LABELS = {
    'all': 'Semua',
    'major_priority': 'Tunggakan besar',
    'moderate_severe': 'Tunggakan kecil–menengah',
    'partial': 'Tunggakan sebagian',
}
PROFILE_SUBTITLES = {
    'major_priority': 'Mayoritas/seluruh saldo menunggak',
    'moderate_severe': 'Mayoritas/seluruh saldo menunggak',
    'partial': 'Sebagian kecil saldo menunggak',
}
_POPOVER_WIDGET_KEYS = (
    MONITOR_FILTERS[1],
    'monitor_category',
    'monitor_nominal',
    'monitor_condition',
    'monitor_maturity_status',
)
DEFAULTS=dict(monitor_scope='Perlu Ditinjau',monitor_search='',monitor_category=None,
              monitor_segment='all',monitor_nominal=None,monitor_condition='all',monitor_sort='arrears_desc',monitor_page=1,
              monitor_page_size=10,monitor_detail=None,monitor_expected_publication=None,
              monitor_maturity=None,monitor_maturity_status=None,monitor_concentration=None)
_TABLE=st.components.v2.component('monitor_table',html='<div class="pm-table-mount"></div>',
                                js=(ROOT/'assets/js/monitor_table.js').read_text(encoding='utf-8'),isolate_styles=False)
_PROFILE=st.components.v2.component('monitor_profile_cards', html='<div class="pm-seg-mount"></div>',
                                  js=(ROOT/'assets/js/monitor_segments.js').read_text(encoding='utf-8'), isolate_styles=False)


def mark_monitor_drilldown():
    st.session_state['_bmt_monitor_drilldown'] = True


def initialize():
    saved=st.session_state.pop('_simulation_monitor_return',None)
    # A new drilldown clears/changes monitor_detail and supersedes this return.
    if saved and saved.get('monitor_detail')==st.session_state.get('monitor_detail'):
        for key,value in saved.items():st.session_state[key]=value
    for key,value in DEFAULTS.items():st.session_state.setdefault(key,value)
    if st.session_state['monitor_segment'] not in PROFILE_LABELS:
        st.session_state['monitor_segment'] = 'all'
    st.session_state.setdefault('monitor_detail_visit',0)
    conc=st.session_state.get('monitor_concentration') or {}
    if conc.get('dimension')=='nominal' and conc.get('key') in NOMINAL_LABELS and st.session_state.get('monitor_nominal') is None:
        st.session_state['monitor_nominal']=conc['key']
    if conc.get('dimension')=='sector' and str(conc.get('key','')).isdecimal() and st.session_state.get(MONITOR_FILTERS[1]) is None:
        st.session_state[MONITOR_FILTERS[1]]=int(conc['key'])


def load_monitor_styles():
    st.html('<style>'+modern_shell_css()+asset_text(ROOT/'assets/css/monitoring.css')+'</style>')


def _motion_scope(result,*,detail=False):
    scoped=dict(result,metric=(dict(code=result['detail']['financing_code'],visit=st.session_state.get('monitor_detail_visit',0)) if detail else None))
    return (scope_attributes(scoped,'Pemantauan Pembiayaan')+' data-bmt-motion="monitor" data-bmt-context="'+motion_scope(dict(result,metric=None))+'"')


def reset_page():
    # Optional dimensions may be None; these three service inputs may not.
    for key in ('monitor_sort','monitor_condition','monitor_page_size'):
        if st.session_state.get(key) is None:st.session_state[key]=DEFAULTS[key]
    st.session_state['monitor_page']=1
    st.session_state['monitor_detail']=None


def _popover_epoch():
    return int(st.session_state.get('_monitor_popover_epoch', 0) or 0)


def _popover_key(base_key):
    epoch = _popover_epoch()
    return base_key if epoch == 0 else f'{base_key}__r{epoch}'


def _clear_popover_widget_keys():
    prefixes = (*_POPOVER_WIDGET_KEYS, 'monitor_extra_filters')
    for existing in list(st.session_state):
        if any(existing.startswith(prefix + '__r') for prefix in prefixes):
            del st.session_state[existing]


def _prepare_popover_widget(base_key, default):
    wkey = _popover_key(base_key)
    if wkey != base_key and wkey not in st.session_state:
        st.session_state[wkey] = st.session_state.get(base_key, default)
    return wkey


def _sync_popover_value(base_key, wkey, default, callback):
    if wkey != base_key:
        value = st.session_state.get(wkey)
        if value is None and default is not None:
            value = default
            st.session_state[wkey] = default
        st.session_state[base_key] = value
    callback()


def reset_monitor():
    _clear_popover_widget_keys()
    st.session_state['_monitor_popover_epoch'] = 0
    reset_filters(MONITOR_FILTERS)
    if '_simulation_monitor_return' in st.session_state:
        del st.session_state['_simulation_monitor_return']
    for key,value in DEFAULTS.items():st.session_state[key]=value


def reset_monitor_filters():
    # The toolbar clears list filters while preserving the current list view.
    # Incrementing the popover epoch mints fresh widget IDs so a closed popover
    # cannot replay stale client-side widget state on the next interaction.
    view = {key: st.session_state[key] for key in ('monitor_scope', 'monitor_sort', 'monitor_page_size')}
    next_epoch = _popover_epoch() + 1
    reset_monitor()
    st.session_state.update(view)
    st.session_state['_monitor_popover_epoch'] = next_epoch


def open_group_monitoring(raw, scope):
    """Navigate only to a group from the rendered, version-bound snapshot."""
    page_guard('executive')
    identifier=int(raw) if isinstance(raw,str) and raw.isascii() and raw.isdecimal() and len(raw)<=20 else None
    if (identifier is None or str(identifier)!=raw or identifier not in scope.get('ids',[])
            or scope.get('group_by') not in {'marketing','sector'}):
        return False
    marketing,sector=scope['marketing_id'],scope['sector_id']
    if scope['group_by']=='sector':sector=identifier
    else:marketing=identifier
    reset_monitor()
    st.session_state[MONITOR_FILTERS[0]]=marketing
    st.session_state[MONITOR_FILTERS[1]]=sector
    st.session_state['monitor_scope']='Semua Pembiayaan'
    st.session_state['monitor_expected_publication']=scope['publication_id']
    mark_monitor_drilldown()
    st.switch_page(ROOT/'pages/executive/monitoring.py')
    return True


def request_args():
    concentration=st.session_state.get('monitor_concentration') or {}
    maturity_group = st.session_state['monitor_maturity']
    status = st.session_state['monitor_maturity_status']
    nominal = st.session_state['monitor_nominal']
    segment = st.session_state.get('monitor_segment')
    dims = filter_args(MONITOR_FILTERS)
    if dims['sector_id'] == 'linked:unknown':
        dims['sector_id'] = None
    return dict(**dims,
                scope=SCOPES[st.session_state['monitor_scope']],search=st.session_state['monitor_search'],
                collectibility=st.session_state['monitor_category'],condition=st.session_state['monitor_condition'],
                sort=st.session_state['monitor_sort'],page=st.session_state['monitor_page'],
                page_size=st.session_state['monitor_page_size'],detail_code=st.session_state['monitor_detail'],
                expected_publication_id=st.session_state['monitor_expected_publication'],maturity_group=maturity_group,
                maturity_status=status if maturity_group is None and status in STATUS_FILTERS else None,
                nominal_group=nominal if nominal in NOMINAL_LABELS else None,
                priority_segment=segment if st.session_state['monitor_scope']=='Perlu Ditinjau' and segment in SEGMENT_KEYS else None,
                concentration_dimension=concentration.get('dimension'),concentration_group=concentration.get('key'))


def _change_sector():
    conc = st.session_state.get('monitor_concentration')
    if conc and conc.get('dimension') == 'sector':
        st.session_state['monitor_concentration'] = None
    if st.session_state.get(MONITOR_FILTERS[1]) == 'linked:unknown':
        st.session_state[MONITOR_FILTERS[1]] = None
    reset_page()


def _sector_filter(context, concentration):
    base_key = MONITOR_FILTERS[1]
    wkey = _prepare_popover_widget(base_key, None)
    on_change = lambda: _sync_popover_value(base_key, wkey, None, _change_sector)
    if concentration and concentration.get('dimension') == 'sector' and concentration.get('key') == 'unknown':
        options = [{'id': 'linked:unknown', 'label': 'Tidak diketahui'}, *context['sectors']]
        if st.session_state.get(base_key) is None:
            st.session_state[base_key] = 'linked:unknown'
        if st.session_state.get(wkey) is None:
            st.session_state[wkey] = 'linked:unknown'
        dimension_filter('Sektor', options, wkey, on_change=on_change)
        return
    if st.session_state.get(base_key) == 'linked:unknown':
        st.session_state[base_key] = None
    if st.session_state.get(wkey) == 'linked:unknown':
        st.session_state[wkey] = None
    dimension_filter('Sektor', context['sectors'], wkey, on_change=on_change)


def _collectibility_filter(context):
    categories = context['collectibility']
    if any(entry['id'] in REVIEW_CATEGORIES for entry in categories):
        categories = [{'id': 'NPF', 'label': 'Kolektibilitas KL/D/M'}, *categories]
    base_key = 'monitor_category'
    wkey = _prepare_popover_widget(base_key, None)
    dimension_filter(
        'Kolektibilitas',
        categories,
        wkey,
        on_change=lambda: _sync_popover_value(base_key, wkey, None, reset_page),
    )


def _change_nominal():
    conc = st.session_state.get('monitor_concentration')
    if conc and conc.get('dimension') == 'nominal':
        st.session_state['monitor_concentration'] = None
    reset_page()


def _nominal_filter(context):
    base_key = 'monitor_nominal'
    wkey = _prepare_popover_widget(base_key, None)
    entries = context.get('nominal')
    if entries is None:
        labels = dict(NOMINAL_LABELS)
    else:
        labels = {entry['id']: entry['label'] for entry in entries}
    if st.session_state.get(wkey) not in {None, *labels}:
        had_value = st.session_state.get(base_key) is not None
        st.session_state[wkey] = None
        st.session_state[base_key] = None
        if had_value:
            _change_nominal()
            st.rerun()
    st.selectbox(
        'Nominal awal',
        [None, *labels],
        key=wkey,
        placeholder='Semua Nominal',
        format_func=lambda value: 'Semua Nominal' if value is None else labels[value],
        on_change=lambda: _sync_popover_value(base_key, wkey, None, _change_nominal),
        persist_state='session',
    )


def _condition_filter(context):
    base_key = 'monitor_condition'
    wkey = _prepare_popover_widget(base_key, 'all')
    available = context.get('conditions')
    allowed = ('arrears', 'no_arrears') if available is None else tuple(available)
    options = ['all', *(code for code in ('arrears', 'no_arrears') if code in allowed)]
    if st.session_state.get(wkey) not in options:
        changed = st.session_state.get(base_key, 'all') != 'all'
        st.session_state[wkey] = 'all'
        st.session_state[base_key] = 'all'
        if changed:
            reset_page()
            st.rerun()
    st.selectbox(
        'Tunggakan pokok',
        options,
        format_func=CONDITIONS.get,
        key=wkey,
        on_change=lambda: _sync_popover_value(base_key, wkey, 'all', reset_page),
        persist_state='session',
    )


def _change_maturity_status():
    # A manual selection replaces the linked bucket while the publication stays pinned.
    st.session_state['monitor_maturity'] = None
    reset_page()


def _maturity_filter(context, publication, linked_scope):
    base_key = 'monitor_maturity_status'
    wkey = _prepare_popover_widget(base_key, None)
    entries = context.get('maturity_status')
    if entries is None:
        labels = {None: 'Semua', **{code: spec[0] for code, spec in STATUS_FILTERS.items()}}
    else:
        labels = {None: 'Semua', **{entry['id']: entry['label'] for entry in entries}}
    if linked_scope:
        linked_key = 'linked:' + linked_scope['key']
        labels[linked_key] = linked_scope['label'] + ' · sisa pokok positif'
        if st.session_state.get(base_key) != linked_key:
            st.session_state[base_key] = linked_key
        if st.session_state.get(wkey) != linked_key:
            st.session_state[wkey] = linked_key
    elif st.session_state.get(wkey) not in labels:
        had_value = st.session_state.get(base_key) is not None
        st.session_state[wkey] = None
        st.session_state[base_key] = None
        if had_value:
            _change_maturity_status()
            st.rerun()
    has_position = confirmed_position(publication)
    st.selectbox(
        'Status jatuh tempo kontrak',
        list(labels),
        key=wkey,
        format_func=labels.get,
        placeholder='Semua',
        disabled=not has_position,
        on_change=lambda: _sync_popover_value(base_key, wkey, None, _change_maturity_status),
        persist_state='session',
        help=('Dihitung pada tanggal posisi. Belum jatuh tempo mencakup semua tanggal setelah posisi.'
              if has_position else 'Tersedia setelah tanggal posisi laporan dikonfirmasi.'),
    )


def rupiah_clean(value):
    return rupiah(value).removesuffix(',00')


def segment_badge(key):
    if key not in SEGMENT_KEYS:
        return ''
    return f'<span class="pm-seg-badge">{PROFILE_LABELS[key]}</span>'


def segment_profile_html(profile, selected, *, result=None):
    title = '<h2 class="pm-profile-title" id="pm-profile-title">Profil tunggakan</h2>'
    if profile is None:
        return title+'<p class="pm-profile-note">Profil tunggakan belum tersedia untuk laporan ini.</p>'
    total = profile['overdue_principal']
    grid_scope = ''
    if result is not None:
        base_filters = {k: v for k, v in (result.get('filters') or {}).items() if k != 'segment'}
        grid_scope = ' ' + stage_attributes(
            dict(result, filters=base_filters), 'Pemantauan Pembiayaan', 'monitor-profile'
        )
    cards = []
    for key in SEGMENT_KEYS:
        group = profile['groups'][key]
        amount = group['overdue_principal']
        share = percent(amount / total * 100) if total > 0 else None
        stats = f'{number(group["contracts"])} kontrak'
        if share is not None:
            stats += f' · {share} dari total tunggakan'
        else:
            stats += ' · Porsi tidak tersedia'
        active = selected == key
        shown_amount = compact_rupiah(amount, include_thousands=True).removesuffix(',00')
        amount_html = (
            compact_rupiah_markup(amount, shown_amount, include_thousands=True)
            if (result is not None and amount > 0) else shown_amount
        )
        card_motion = f' data-bmt-stage-card data-bmt-visual-key="{key}"' if result is not None else ''
        cards.append(
            f'<button class="pm-profile-card" type="button" data-segment="{key}" aria-pressed="{str(active).lower()}"{card_motion}>'
            f'<span class="pm-profile-label">{PROFILE_LABELS[key]}</span>'
            f'<span class="pm-profile-desc">{PROFILE_SUBTITLES[key]}</span>'
            f'<strong title="{rupiah_clean(amount)}">{amount_html}</strong>'
            f'<span class="pm-profile-note">{stats}</span></button>'
        )
    return (
        title
        + f'<div class="pm-profile-grid"{grid_scope} role="group" aria-labelledby="pm-profile-title">'
        + ''.join(cards) + '</div>'
    )


def select_segment(key):
    if isinstance(key, str) and key in PROFILE_LABELS and key != st.session_state['monitor_segment']:
        st.session_state['monitor_segment'] = key
        reset_page()


def _select_profile_card():
    select_segment(st.session_state['monitor_profile_cards'].select)


def render_segment_profile(result):
    if result['filters']['scope'] != 'review':
        return
    profile = result.get('segment_profile')
    if profile is None and st.session_state['monitor_segment'] != 'all':
        st.session_state['monitor_segment'] = 'all'
        st.rerun()
    with st.container(key='monitor_profile', gap=None):
        html = segment_profile_html(profile, st.session_state['monitor_segment'], result=result)
        if profile is None:
            st.html(html)
        else:
            _PROFILE(data={'html': html}, key='monitor_profile_cards', on_select_change=_select_profile_card)


def render_scopes():
    with st.container(key='monitor_tabs'):
        left,right=st.columns([3,1],vertical_alignment='center')
        with left:st.segmented_control('Cakupan daftar',list(SCOPES),key='monitor_scope',selection_mode='single',required=True,label_visibility='collapsed',on_change=reset_page,persist_state='session',wrap=True)
        with right:
            with st.popover('Dasar daftar',icon=':material/info:',width='content'):
                st.write('Perlu Ditinjau: tunggakan pokok positif atau kolektibilitas Kurang Lancar, Diragukan, atau Macet. Kontrak Lancar dengan tunggakan juga masuk.')
                st.caption('Kontrak menunggak dan KL/D/M dapat tumpang tindih; jangan menjumlahkan kedua hitungan sebagai kontrak unik.')
                st.markdown('**Profil tunggakan**')
                st.write('Tunggakan besar dan Tunggakan kecil–menengah sama-sama berporsi tinggi terhadap sisa pokok, dengan nominal berbeda. Tunggakan sebagian berporsi lebih rendah.')
                st.caption('Kecil–menengah mengacu pada nominal tunggakan. Profil menggambarkan saldo pada tanggal laporan. Saat tidak ada kartu profil yang dipilih, daftar juga mencakup kontrak yang tidak dapat dikelompokkan.')


def controls(context, *, publication, maturity=None, concentration=None):
    if concentration:
        st.caption('Filter Konsentrasi aktif: '+concentration['label']+'. ')
    if maturity:
        st.caption('Filter jatuh tempo aktif: '+maturity['label']+' · Tanggal posisi: '+calendar_date(maturity['position_date'])+' · sisa pokok > 0.')
    extra_count = sum((
        st.session_state.get(MONITOR_FILTERS[1]) is not None or bool(concentration and concentration['dimension']=='sector'),
        st.session_state.get('monitor_category') is not None,
        st.session_state.get('monitor_nominal') is not None or bool(concentration and concentration['dimension']=='nominal'),
        st.session_state.get('monitor_condition', 'all') != 'all',
        bool(st.session_state.get('monitor_maturity_status') or maturity),
    ))
    label = f'Filter lainnya ({extra_count})' if extra_count else 'Filter lainnya'
    segment_active = st.session_state.get('monitor_scope') == 'Perlu Ditinjau' and st.session_state.get('monitor_segment', 'all') != 'all'
    filters_active = bool(extra_count or concentration or st.session_state.get(MONITOR_FILTERS[0]) is not None
                          or st.session_state.get('monitor_search', '').strip() or segment_active)
    with st.container(key='monitor_filters',border=True,gap=None):
        with st.container(key='monitor_filter_primary'):
            search, marketing, extras, reset = st.columns([1.2, 1, 1, 1], vertical_alignment='center')
            with search:st.text_input('Cari pembiayaan',key='monitor_search',placeholder='Cari pembiayaan…',max_chars=64,icon=':material/search:',label_visibility='collapsed',on_change=reset_page,persist_state='session')
            with marketing:dimension_filter('Marketing',context['marketing'],MONITOR_FILTERS[0],on_change=reset_page)
            with extras:
                with st.popover(label, icon=':material/filter_list:', key=_popover_key('monitor_extra_filters'), wrap=True):
                    _sector_filter(context, concentration)
                    _collectibility_filter(context)
                    _nominal_filter(context)
                    _condition_filter(context)
                    _maturity_filter(context, publication, maturity)
                st.html(f'<span class="pm-extra-state" data-active="{str(bool(extra_count)).lower()}" hidden></span>')
            with reset:
                st.button('Reset filter',key='monitor_reset_filters',on_click=reset_monitor_filters,icon=':material/restart_alt:',
                          width='content',disabled=not filters_active)


def badge(code, label=None):
    label=CATEGORIES[code][0] if code in CATEGORIES and code != 'UNKNOWN' else label or CATEGORIES['UNKNOWN'][0]
    safe_code=code.lower() if code in CATEGORIES else 'unknown'
    return f'<span class="bmt-category bmt-category-{safe_code}">{escape(label)}</span>'


def _maturity_badge(row):
    return ('<span class="pm-maturity-badge">Lewat jatuh tempo</span>'
            if row.get('maturity_overdue_days') is not None else '')


def _date_text(value):
    return value.strftime('%d-%m-%Y') if type(value) is date else '—'


def _review_reason_text(row):
    reasons = []
    for reason in row['review_reason'].split('; '):
        if reason == 'Tunggakan pokok tercatat':
            reasons.append('Ada tunggakan pokok')
        elif reason.startswith('Kolektibilitas ') and row['collectibility_code'] in REVIEW_CATEGORIES:
            reasons.append(f'Kolektibilitas {CATEGORIES[row["collectibility_code"]][0]}')
    if len(reasons) > 1:
        reasons[1] = reasons[1][0].lower() + reasons[1][1:]
    return '; '.join(reasons)


def table_html(result):
    review=result['filters'].get('scope')=='review'
    headings=('Kode Pembiayaan','Marketing','Kolektibilitas',*(('Sisa pokok',) if not review else ()),
              'Tunggakan pokok' if review else 'Tunggakan Pokok','Jatuh tempo kontrak','Alasan Ditinjau','Aksi')
    rows=[]
    for row in result['rows']:
        code=escape(row['financing_code'])
        maturity=('<div class="pm-maturity-cell"><span>'+_date_text(row['maturity_date'])+'</span>'
                  +_maturity_badge(row)+'</div>')
        profile_badge = segment_badge(row.get('priority_segment_key'))
        reason_cell = escape(_review_reason_text(row) or '—')
        values=(f'<div class="pm-code-cell"><code>{code}</code>{profile_badge}</div>',escape(row['marketing_name'] or 'Tidak diketahui'),
                badge(row['collectibility_code'],row.get('collectibility_label')),
                *((rupiah_clean(row['outstanding_principal']),) if not review else ()),
                '<strong class="pm-overdue">'+rupiah_clean(row['overdue_principal'])+'</strong>',
                maturity,reason_cell,f'<button type="button" data-detail="{code}" aria-label="Lihat Detail {code}">Lihat Detail →</button>')
        rows.append('<tr>'+''.join('<td>'+value+'</td>' for value in values)+'</tr>')
    if not rows:rows=[f'<tr><td colspan="{len(headings)}">Tidak ada pembiayaan dalam cakupan filter ini.</td></tr>']
    table_class='pm-table pm-table-review' if review else 'pm-table'
    return '<div class="pm-table-shell" '+_motion_scope(result)+' data-bmt-monitor-enter><div class="pm-table-scroll" tabindex="0" role="region" aria-label="Daftar pembiayaan"><table class="'+table_class+'"><thead><tr>'+''.join('<th scope="col">'+x+'</th>' for x in headings)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div></div>'


def _open_detail():
    st.session_state['monitor_detail']=st.session_state['monitor_table'].open
    st.session_state['monitor_detail_visit']+=1


def page_move(step):
    st.session_state['monitor_page']+=step


def close_detail():
    st.session_state['monitor_detail']=None
    from src.ui.executive.detail_simulation import reset
    reset()


def summary_html(result):
    """Whole-filter aggregates supplied by the service, never page-row sums."""
    total=result['summary']
    return ('<div class="pm-scope-summary" aria-label="Ringkasan seluruh hasil filter">'
            f'<strong>{number(total["contracts"])} kontrak</strong>'
            f'<span>Sisa pokok <b title="{rupiah(total["outstanding_principal"])}">{compact_rupiah(total["outstanding_principal"])}</b></span>'
            f'<span>Tunggakan pokok <b title="{rupiah(total["overdue_principal"])}">{compact_rupiah(total["overdue_principal"])}</b></span>'
            f'<span class="pm-overlap" title="Kontrak menunggak dan KL/D/M dapat tumpang tindih; tidak dijumlahkan.">{number(total["contracts_with_arrears"])} menunggak · {number(total["npf_contracts"])} KL/D/M <small>(beririsan)</small></span></div>')


def render_list(result):
    total=result['summary']
    st.session_state['monitor_page']=result['page']
    with st.container(key='monitor_list',border=True):
        with st.container(key='monitor_list_header'):
            heading, sort = st.columns([3, 1], vertical_alignment='center')
            with heading:
                st.html('<h2 class="pm-list-title">Daftar Pembiayaan</h2>'+summary_html(result))
            with sort:
                st.selectbox('Urutkan',list(SORTS),format_func=SORTS.get,key='monitor_sort',on_change=reset_page,persist_state='session')
        _TABLE(data={'html':table_html(result)},key='monitor_table',on_open_change=_open_detail)
        st.html('<div class="pm-table-footer">Kode anonim terikat versi data.</div>')
    # Native pagination keeps the existing keys and callbacks.
    with st.container(key='monitor_pagination',gap=None):
        left,previous,middle,next_col,size=st.columns([1.8,1.4,1,1.2,1.2],vertical_alignment='center')
        first=(result['page']-1)*result['page_size']+1 if total['contracts'] else 0
        with left:st.caption(f'{number(first)}–{number(first+len(result["rows"])-1 if first else 0)} dari {number(total["contracts"])} kontrak')
        with previous:st.button('Sebelumnya',disabled=result['page']==1,on_click=page_move,args=(-1,))
        with middle:st.caption(f'Halaman {result["page"]} / {result["pages"]}')
        with next_col:st.button('Berikutnya',disabled=result['page']==result['pages'],on_click=page_move,args=(1,))
        with size:st.selectbox('Baris per halaman',[5,10,25,50],index=None,key='monitor_page_size',label_visibility='collapsed',on_change=reset_page,persist_state='session')


def principal_condition(outstanding, overdue):
    balance = rupiah_clean(outstanding) if outstanding is not None else 'belum tersedia'
    arrears = rupiah_clean(overdue) if overdue is not None else 'belum tersedia'
    if outstanding is not None and overdue is not None:
        if outstanding > 0 and overdue == outstanding:
            return f'Seluruh sisa pokok {balance} sudah menunggak.'
        if 0 < overdue < outstanding:
            return f'Dari sisa pokok {balance}, {arrears} sudah menunggak.'
        if outstanding > 0 and overdue == 0:
            return f'Sisa pokok {balance}. Tidak ada tunggakan pokok tercatat.'
        if outstanding == overdue == 0:
            return 'Sisa pokok dan tunggakan pokok tercatat Rp0.'
    return f'Sisa pokok {balance}. Tunggakan pokok {arrears}.'


def balance_detail_html(row):
    outstanding = row.get('outstanding_principal')
    overdue = row.get('overdue_principal')
    margin = row.get('remaining_margin')
    installment = row.get('source_installment_principal')
    if outstanding is not None and overdue is not None and outstanding > 0 and overdue >= 0:
        ratio = percent(overdue / outstanding * 100)
    else:
        ratio = '—'
    items = [
        ('Sisa pokok', rupiah_clean(outstanding)),
        ('Tunggakan pokok', rupiah_clean(overdue)),
        ('Porsi tunggakan', ratio),
        ('Sisa margin', rupiah_clean(margin)),
    ]
    if installment is not None:
        items.append(('Angsuran pokok per periode', rupiah_clean(installment)))
    fields = ''.join(f'<div><dt>{label}</dt><dd>{escape(value)}</dd></div>' for label, value in items)
    notes = [
        'Sisa margin merupakan margin kontrak yang belum terbayar pada tanggal laporan '
        '(mencakup porsi menunggak dan berjalan), tidak termasuk simulasi pokok.'
    ]
    if installment is not None:
        notes.append('Angsuran pokok per periode belum termasuk margin; satuan periode sumber belum dikonfirmasi.')
    note_html = ''.join(f'<p class="pm-balance-note">{escape(note)}</p>' for note in notes)
    return f'<section class="pm-detail-panel pm-balance-detail"><dl>{fields}</dl>{note_html}</section>'


def detail_html(result):
    row = result['detail']
    publication = result['publication']
    position = ('Tanggal posisi: ' + calendar_date(publication['position_date']) if confirmed_position(publication)
                else 'Tanggal posisi belum dikonfirmasi')
    status = badge(row['collectibility_code'], row.get('collectibility_label')) + segment_badge(row.get('priority_segment_key'))
    heading = (f'<div class="pm-detail-heading" {_motion_scope(result, detail=True)} data-bmt-monitor-detail>'
               f'<div class="pm-detail-identity"><code>{escape(row["financing_code"])}</code>'
               f'<div class="pm-status-badges">{status}</div></div>'
               f'<p class="pm-detail-position">{escape(position)}</p></div>')
    condition = principal_condition(row['outstanding_principal'], row['overdue_principal'])
    reason = _review_reason_text(row)
    reason_html = f'<p class="pm-detail-reason"><strong>Alasan ditinjau:</strong> {escape(reason)}</p>' if reason else ''
    maturity = _date_text(row['maturity_date'])
    if row.get('date_anomaly'):
        maturity = 'Tanggal tidak valid pada laporan'
    elif row.get('maturity_overdue_days') is not None and confirmed_position(publication):
        maturity += f' · Kontrak telah lewat jatuh tempo {number(row["maturity_overdue_days"])} hari'
    # The report has no verified mapping for its recorded tenor/unit codes.
    information = (
        ('Marketing', row['marketing_name'] or 'Tidak diketahui'),
        ('Sektor', row['sector_name'] or 'Tidak diketahui'),
        ('Nominal awal', rupiah_clean(row['original_principal'])),
        ('Tanggal realisasi', _date_text(row['realization_date'])),
        ('Jatuh tempo kontrak', maturity),
    )
    fields = ''.join(f'<div><dt>{label}</dt><dd>{escape(value)}</dd></div>' for label, value in information)
    return (heading + '<section class="pm-detail-summary"><h3>Kondisi pokok</h3>'
            f'<p>{escape(condition)}</p></section>{reason_html}'
            f'<section class="pm-detail-panel"><h3>Informasi kontrak</h3><dl>{fields}</dl></section>')


@st.dialog('Detail Pembiayaan',width='large',on_dismiss=close_detail)
def detail_dialog(result):
    page_guard('executive')
    from src.auth.actions import read_monitoring
    from src.auth.ui import protected_action
    original=result.get('detail')
    if original:
        result=protected_action(read_monitoring,detail_code=original['financing_code'],scope='all',
            expected_publication_id=result['publication']['publication_id'])
    row=result['detail']
    with st.container(key='monitor_detail_body',gap=None):
        if row is None:
            from src.ui.executive.detail_simulation import reset
            reset()
            st.info('Versi publikasi telah berubah atau pembiayaan tidak ditemukan. Kembali ke daftar untuk memilih ulang.')
        else:
            st.html(detail_html(result))
            has_balance = any(
                row.get(field) is not None
                for field in ('outstanding_principal', 'overdue_principal', 'remaining_margin', 'source_installment_principal')
            )
            if has_balance:
                with st.expander('Rincian saldo'):
                    st.html(balance_detail_html(row))
            deposits = row.get('recent_deposits')
            if deposits is not None:
                st.markdown('#### Setoran pokok terakhir')
                if deposits:
                    st.table([{'Tanggal': _date_text(entry['posted_on']), 'Setoran pokok': rupiah_clean(entry['principal'])}
                              for entry in deposits])
                else:
                    st.caption('Tidak ada setoran pokok tercatat dalam periode ini.')
            if row['outstanding_principal'] is not None and row['outstanding_principal'] > 0:
                from src.ui.executive.detail_simulation import render
                render(result)
        with st.container(key='monitor_detail_actions'):
            if st.button('Kembali ke daftar', on_click=close_detail, icon=':material/arrow_back:'):
                st.rerun()
        # Portal fragments signal the existing controller only when record,
        # visit or calculated scenario changes. No extra observer/runtime.
        from src.ui.executive.motion import present_monitor_detail
        stored=st.session_state.get('monitor_sim_result') or {}
        present_monitor_detail(((result['publication'] or {}).get('publication_id'),row['financing_code'] if row else None,
            st.session_state.get('monitor_detail_visit',0),stored.get('signature')))
