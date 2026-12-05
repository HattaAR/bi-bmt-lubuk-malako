"""Native monitoring controls and scoped table/detail from referensi desain UI."""
from datetime import date
from html import escape
import streamlit as st
from src.services.concentration_groups import NOMINAL_LABELS
from src.services.maturity import RANGES, STATUS_FILTERS, confirmed_position
from src.services.review_criteria import REVIEW_CATEGORIES
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import MONITOR_FILTERS, CATEGORIES, filter_args, dimension_filter, reset_filters,modern_shell_css
from src.ui.shared.formatters import number, rupiah, compact_rupiah
from src.ui.shared.assets import asset_text
from src.ui.shared.header import calendar_date
from src.ui.executive.motion import scope_attributes,motion_scope
from src.auth.ui import page_guard

SCOPES={'Perlu Ditinjau':'review','Semua Pembiayaan':'all'}
SORTS={'arrears_desc':'Tunggakan pokok terbesar','outstanding_desc':'Sisa pokok terbesar','maturity_asc':'Tanggal jatuh tempo paling awal','maturity_desc':'Tanggal jatuh tempo paling akhir'}
CONDITIONS={'all':'Semua','arrears':'Memiliki tunggakan pokok','no_arrears':'Tanpa tunggakan pokok'}
DEFAULTS=dict(monitor_scope='Perlu Ditinjau',monitor_search='',monitor_category=None,
              monitor_nominal=None,monitor_condition='all',monitor_sort='arrears_desc',monitor_page=1,
              monitor_page_size=10,monitor_detail=None,monitor_expected_publication=None,
              monitor_maturity=None,monitor_maturity_status=None,monitor_concentration=None)
_TABLE=st.components.v2.component('monitor_table',html='<div class="pm-table-mount"></div>',
                                js=(ROOT/'assets/js/monitor_table.js').read_text(encoding='utf-8'),isolate_styles=False)


def mark_monitor_drilldown():
    st.session_state['_bmt_monitor_drilldown'] = True


def initialize():
    saved=st.session_state.pop('_simulation_monitor_return',None)
    # A new drilldown clears/changes monitor_detail and supersedes this return.
    if saved and saved.get('monitor_detail')==st.session_state.get('monitor_detail'):
        for key,value in saved.items():st.session_state[key]=value
    for key,value in DEFAULTS.items():st.session_state.setdefault(key,value)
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


def reset_monitor():
    reset_filters(MONITOR_FILTERS)
    if '_simulation_monitor_return' in st.session_state:
        del st.session_state['_simulation_monitor_return']
    for key,value in DEFAULTS.items():st.session_state[key]=value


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
                concentration_dimension=concentration.get('dimension'),concentration_group=concentration.get('key'))


def _change_sector():
    conc = st.session_state.get('monitor_concentration')
    if conc and conc.get('dimension') == 'sector':
        st.session_state['monitor_concentration'] = None
    if st.session_state.get(MONITOR_FILTERS[1]) == 'linked:unknown':
        st.session_state[MONITOR_FILTERS[1]] = None
    reset_page()


def _sector_filter(context, concentration):
    if concentration and concentration.get('dimension') == 'sector' and concentration.get('key') == 'unknown':
        key = MONITOR_FILTERS[1]
        options = [{'id': 'linked:unknown', 'label': 'Tidak diketahui'}, *context['sectors']]
        if st.session_state.get(key) is None:
            st.session_state[key] = 'linked:unknown'
        dimension_filter('Sektor', options, key, on_change=_change_sector)
        return
    if st.session_state.get(MONITOR_FILTERS[1]) == 'linked:unknown':
        st.session_state[MONITOR_FILTERS[1]] = None
    dimension_filter('Sektor', context['sectors'], MONITOR_FILTERS[1], on_change=_change_sector)


def _change_nominal():
    conc = st.session_state.get('monitor_concentration')
    if conc and conc.get('dimension') == 'nominal':
        st.session_state['monitor_concentration'] = None
    reset_page()


def _nominal_filter():
    key = 'monitor_nominal'
    if st.session_state.get(key) not in {None, *NOMINAL_LABELS}:
        st.session_state[key] = None
    st.selectbox('Nominal Awal', [None, *NOMINAL_LABELS], key=key, placeholder='Semua Nominal',
                 format_func=lambda value: 'Semua Nominal' if value is None else NOMINAL_LABELS[value],
                 on_change=_change_nominal, persist_state='session')


def _change_maturity_status():
    # A manual selection replaces the linked bucket while the publication stays pinned.
    st.session_state['monitor_maturity'] = None
    reset_page()


def _maturity_filter(publication, linked_scope):
    key = 'monitor_maturity_status'
    labels = {None: 'Semua', **{code: spec[0] for code, spec in STATUS_FILTERS.items()}}
    if linked_scope:
        linked_key = 'linked:' + linked_scope['key']
        labels[linked_key] = linked_scope['label'] + ' · sisa pokok positif'
        if st.session_state[key] != linked_key:
            st.session_state[key] = linked_key
    elif st.session_state[key] not in labels:
        st.session_state[key] = None
    has_position = confirmed_position(publication)
    st.selectbox('Status Jatuh Tempo', list(labels), key=key, format_func=labels.get,
                 placeholder='Semua', disabled=not has_position, on_change=_change_maturity_status, persist_state='session',
                 help=('Dihitung pada tanggal posisi. Belum jatuh tempo mencakup semua tanggal setelah posisi.'
                       if has_position else 'Tersedia setelah tanggal posisi laporan dikonfirmasi.'))


def controls(context,*,publication,maturity=None,concentration=None):
    if concentration:
        st.caption('Filter Konsentrasi aktif: '+concentration['label']+'. ')
    if maturity:
        st.caption('Filter jatuh tempo aktif: '+maturity['label']+' · Tanggal posisi: '+calendar_date(maturity['position_date'])+' · sisa pokok > 0.')
    with st.container(key='monitor_tabs'):
        left,right=st.columns([3,1],vertical_alignment='center')
        with left:st.segmented_control('Cakupan daftar',list(SCOPES),key='monitor_scope',selection_mode='single',required=True,label_visibility='collapsed',on_change=reset_page,persist_state='session')
        with right:
            with st.popover('Dasar daftar',icon=':material/info:',width='content'):
                st.write('Perlu Ditinjau: tunggakan pokok positif atau kolektibilitas Kurang Lancar, Diragukan, atau Macet. Kontrak Lancar dengan tunggakan juga masuk.')
                st.caption('Kontrak menunggak dan KL/D/M dapat tumpang tindih; jangan menjumlahkan kedua hitungan sebagai kontrak unik.')
    with st.container(key='monitor_filters',border=True,gap=None):
      with st.container(key='monitor_filter_primary'):
        first=st.columns([1.2,1,1,0.7],vertical_alignment='center')
        with first[0]:st.text_input('Cari kode pembiayaan',key='monitor_search',placeholder='Cari kode pembiayaan…',max_chars=64,icon=':material/search:',label_visibility='collapsed',on_change=reset_page,persist_state='session')
        with first[1]:dimension_filter('Marketing',context['marketing'],MONITOR_FILTERS[0],on_change=reset_page)
        with first[2]:_sector_filter(context,concentration)
        with first[3]:st.button('Reset filter',on_click=reset_monitor,icon=':material/restart_alt:',width='content')
      with st.container(key='monitor_filter_secondary'):
        second=st.columns([1,1.2,1,1.1,1.15],vertical_alignment='bottom')
        categories=context['collectibility']
        if any(entry['id'] in REVIEW_CATEGORIES for entry in categories):
            categories=[{'id': 'NPF', 'label': 'Kolektibilitas KL/D/M'},*categories]
        with second[0]:dimension_filter('Kolektibilitas',categories,'monitor_category',on_change=reset_page)
        with second[1]:_nominal_filter()
        with second[2]:st.selectbox('Tunggakan Pokok',list(CONDITIONS),index=None,format_func=CONDITIONS.get,key='monitor_condition',on_change=reset_page,persist_state='session')
        with second[3]:_maturity_filter(publication,maturity)
        with second[4]:st.selectbox('Urutkan',list(SORTS),index=None,format_func=SORTS.get,key='monitor_sort',on_change=reset_page,persist_state='session')


def badge(code, label=None):
    label=label or CATEGORIES.get(code,CATEGORIES['UNKNOWN'])[0]
    safe_code=code.lower() if code in CATEGORIES else 'unknown'
    return f'<span class="bmt-category bmt-category-{safe_code}">{escape(label)}</span>'


def _maturity_badge(row):
    return ('<span class="pm-maturity-badge">Lewat jatuh tempo</span>'
            if row.get('maturity_overdue_days') is not None else '')


def _status_badges(row):
    return ('<div class="pm-status-badges">'
            +badge(row['collectibility_code'],row.get('collectibility_label'))+_maturity_badge(row)+'</div>')


def _date_text(value):
    return value.strftime('%d-%m-%Y') if type(value) is date else '—'


def _tenor_text(value):
    formatted = number(value, 2)
    return formatted.rstrip('0').rstrip(',') if ',' in formatted else formatted


def table_html(result):
    review=result['filters'].get('scope')=='review'
    headings=('Kode Pembiayaan','Marketing','Kolektibilitas',*(('Sisa pokok',) if not review else ()),
              'Tunggakan pokok' if review else 'Tunggakan Pokok','Jatuh Tempo','Alasan Ditinjau','Aksi')
    rows=[]
    for row in result['rows']:
        code=escape(row['financing_code'])
        maturity=('<div class="pm-maturity-cell"><span>'+_date_text(row['maturity_date'])+'</span>'
                  +_maturity_badge(row)+'</div>')
        values=(f'<code>{code}</code>',escape(row['marketing_name'] or 'Tidak diketahui'),
                badge(row['collectibility_code'],row.get('collectibility_label')),
                *((rupiah(row['outstanding_principal']),) if not review else ()),
                '<strong class="pm-overdue">'+rupiah(row['overdue_principal'])+'</strong>',
                maturity,escape(row['review_reason']),f'<button type="button" data-detail="{code}" aria-label="Lihat Detail {code}">Lihat Detail →</button>')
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
            st.html('<h2 class="pm-list-title">Daftar Pembiayaan</h2>'+summary_html(result))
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
    balance = rupiah(outstanding).removesuffix(',00')
    arrears = rupiah(overdue).removesuffix(',00')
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


def detail_html(result):
    row=result['detail']
    heading='<div class="pm-detail-heading" '+_motion_scope(result,detail=True)+' data-bmt-monitor-detail><code>'+escape(row['financing_code'])+'</code>'+_status_badges(row)+'</div>'
    aging = ''
    if row.get('maturity_overdue_days') is not None:
        bucket = RANGES[row['maturity_aging']][0].removeprefix('Lewat ')
        aging = '<p class="pm-maturity-age">'+escape(f"Lewat {number(row['maturity_overdue_days'])} hari ({bucket})")+'</p>'
    condition=principal_condition(row['outstanding_principal'],row['overdue_principal'])
    information=(('Marketing',row['marketing_name']),('Sektor',row['sector_name']),
                 ('Nominal pembiayaan awal',rupiah(row['original_principal'])),('Tanggal realisasi',_date_text(row['realization_date'])),
                 ('Tenor sesuai sumber',_tenor_text(row['recorded_tenor'])),('Satuan periode (kode sumber)',row['installment_unit_code']),
                 ('Jatuh tempo kontrak',_date_text(row['maturity_date'])))
    position=(('Angsuran pokok per periode',rupiah(row.get('source_installment_principal'))),)
    blocks=[]
    tips={'Nominal pembiayaan awal':'Pokok awal akad, berbeda dari sisa pokok yang belum dibayar.',
          'Jatuh tempo kontrak':'Tanggal akhir kontrak, bukan jatuh tempo setiap angsuran.',
          'Angsuran pokok per periode':'Nilai asli angsuran_pokok, belum termasuk margin. Periode kode sumber belum diterjemahkan menjadi bulan/minggu.'}
    for title,values in (('Informasi kontrak',information),('Saldo/status pada data laporan',position)):
        fields=''.join('<div title="'+escape(tips.get(label,''),quote=True)+'"><dt>'+label+'</dt><dd>'+escape(str(value))+'</dd></div>'
                       for label,value in values if value not in (None,'','—'))
        if fields:
            blocks.append('<section class="pm-detail-panel"><h3>'+title+'</h3><dl>'+fields+'</dl></section>')
    anomaly='<p class="pm-detail-warning">Tanggal jatuh tempo anomali pada sumber. Nominal kontrak tetap diperhitungkan.</p>' if row.get('date_anomaly') else ''
    return (heading+aging+'<section class="pm-detail-summary"><h3>Kondisi pokok</h3><p>'+escape(condition)+'</p></section><p class="pm-detail-reason"><strong>Alasan ditinjau:</strong> '+escape(row['review_reason'])+'</p>'+
            '<div class="pm-detail-grid">'+''.join(blocks)+'</div>'+anomaly)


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
            unknown=not confirmed_position(result['publication'])
            st.caption('Tunggakan pokok sudah termasuk dalam sisa pokok.'+
                       (' Tanggal posisi belum dikonfirmasi; indikator waktu tidak dihitung.' if unknown else ''))
            if row.get('source_installment_principal') is not None:
                st.caption('Angsuran pokok belum termasuk margin. Pemetaan kode periode ke bulan/minggu belum terverifikasi.')
            if row['remaining_margin'] is not None:
                with st.expander('Rincian saldo'):
                    st.write(f"Sisa margin menurut laporan BMT: {rupiah(row['remaining_margin'])}")
                    st.caption('Sisa margin tidak menunjukkan tunggakan margin.')
            deposits = row.get('recent_deposits')
            if deposits is not None:
                st.markdown('#### Setoran pokok terakhir')
                if deposits:
                    st.table([{'Tanggal': _date_text(entry['posted_on']), 'Setoran pokok': rupiah(entry['principal'])}
                              for entry in deposits])
                else:
                    st.caption('Tidak ada setoran pokok tercatat dalam periode ini.')
            from src.ui.executive.detail_simulation import render
            render(result)
            with st.expander('Konteks sumber'):
                st.caption(f'Publikasi {result["publication"]["publication_id"]} · Dataset {result["publication"]["dataset_version_id"]} · Sheet {row["source_sheet"]} · Baris sumber {row["source_row_number"]}')
        with st.container(key='monitor_detail_actions',horizontal=True,vertical_alignment='center'):
            if st.button('Kembali ke daftar',on_click=close_detail,icon=':material/arrow_back:'):st.rerun()
        # Portal fragments signal the existing controller only when record,
        # visit or calculated scenario changes. No extra observer/runtime.
        from src.ui.executive.motion import present_monitor_detail
        stored=st.session_state.get('monitor_sim_result') or {}
        present_monitor_detail(((result['publication'] or {}).get('publication_id'),row['financing_code'] if row else None,
            st.session_state.get('monitor_detail_visit',0),stored.get('signature')))
