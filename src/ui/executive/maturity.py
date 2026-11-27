"""Maturity presentation over one read-only service result; no business query."""
from decimal import Decimal
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.services.maturity import RANGES
from src.ui.executive.layout import FILTER_KEYS,CATEGORIES,modern_shell_css
from src.ui.shared.formatters import number,rupiah,compact_rupiah,percent
from src.ui.shared.paths import ROOT
from src.ui.shared.assets import asset_text
from src.ui.executive.motion import stage_attributes


def load_styles():
    shell=modern_shell_css().replace('.st-key-home_redesign','.st-key-executive_maturity')
    st.html('<style>'+shell+asset_text(ROOT/'assets/css/maturity.css')+'</style>')


def kpis_html(result):
    by_key={g['key']:g for g in result['groups']};cards=[]
    for key in ('overdue','due','next30'):
        g=by_key.get(key)
        motion=' data-bmt-stage-card data-bmt-visual-key="'+key+'"' if g is not None else ''
        cards.append('<article'+motion+'><span>'+RANGES[key][0]+'</span><strong>'+('—' if g is None else number(g['contracts'])+' kontrak')+
            '</strong><b>Sisa pokok '+('—' if g is None else rupiah(g['outstanding_principal']))+'</b></article>')
    attributes=stage_attributes(result,'Jatuh Tempo Pembiayaan','maturity-kpis') if by_key else ''
    return '<section class="mt-kpis" '+attributes+' aria-label="Ringkasan jatuh tempo">'+''.join(cards)+'</section>'


def _width(value,maximum):
    return Decimal(100)*value/maximum if maximum>0 else Decimal(0)


def charts_html(result):
    if not result['groups']:return ''
    max_group=max((g['outstanding_principal'] for g in result['groups']),default=Decimal(0))
    main=[]
    for g in result['groups']:
        text=number(g['contracts'])+' kontrak · '+rupiah(g['outstanding_principal'])
        label=g['label']
        tip=label+': '+text+'. Sisa pokok positif; tanggal kontrak dibanding tanggal posisi laporan.'
        main.append('<div class="mt-row" tabindex="0" data-group="'+g['key']+'" data-count="'+str(g['contracts'])+'" data-amount="'+str(g['outstanding_principal'])+'" title="'+escape(tip,quote=True)+'" aria-label="'+escape(tip,quote=True)+'">'+
            '<div class="mt-row-caption"><span>'+label+'</span><b>'+number(g['contracts'])+' kontrak · '+compact_rupiah(g['outstanding_principal'])+'</b></div>'+
            '<div class="mt-track"><i data-bmt-stage-bar data-bmt-visual-key="'+g['key']+'" data-bmt-geometry="'+str(g['outstanding_principal'])+'|'+str(max_group)+'" style="width:'+str(_width(g['outstanding_principal'],max_group))+'%"></i></div></div>')
    maximum=max((g['outstanding_principal'] for g in result['aging']),default=Decimal(0))
    aging=[]
    for g in result['aging']:
        parts=[]
        for code,c in g['categories'].items():
            if c['outstanding_principal']<=0:continue
            label,color=CATEGORIES[code]
            share=c['outstanding_principal']/g['outstanding_principal']*100
            tip=label+': '+number(c['contracts'])+' kontrak; '+rupiah(c['outstanding_principal'])+'; '+percent(share)+' dari sisa pokok kelompok '+g['label']+'.'
            parts.append('<i tabindex="0" aria-label="'+escape(tip,quote=True)+'" title="'+escape(tip,quote=True)+'" data-category="'+code+'" style="width:'+str(_width(c['outstanding_principal'],maximum))+'%;background:'+color+'"></i>')
        aging.append('<div class="mt-row" data-aging="'+g['key']+'"><div class="mt-row-caption"><span>'+g['label']+'</span><b>'+number(g['contracts'])+' kontrak · '+compact_rupiah(g['outstanding_principal'])+'</b></div><div class="mt-track mt-stack" data-bmt-stage-bar data-bmt-visual-key="'+g['key']+'" data-bmt-geometry="'+str(g['outstanding_principal'])+'|'+str(maximum)+'|'+escape(str(g['categories']),quote=True)+'">'+''.join(parts)+'</div></div>')
    legend=''.join('<span><i style="background:'+color+'"></i>'+label+'</span>' for label,color in CATEGORIES.values())
    return '<section class="mt-chart-grid"><article class="mt-panel" data-bmt-stage-enter '+stage_attributes(result,'Jatuh Tempo Pembiayaan','maturity-distribution')+'><h2>Sisa pokok menurut jatuh tempo</h2>'+''.join(main)+'<div class="mt-axis"><span>Rp0</span><span>'+compact_rupiah(max_group)+'</span></div></article>'+\
        '<article class="mt-panel" data-bmt-stage-enter '+stage_attributes(result,'Jatuh Tempo Pembiayaan','maturity-aging')+'><h2>Kolektibilitas kontrak yang sudah lewat jatuh tempo</h2><div class="mt-legend">'+legend+'</div>'+''.join(aging)+'<div class="mt-axis"><span>Rp0</span><span>'+compact_rupiah(maximum)+'</span></div></article></section>'


def open_monitoring(result,key=None):
    page_guard('executive')
    if key is None:key=st.session_state.get('maturity_selected_group')
    if key not in RANGES or result.get('status') not in {'available','empty_selection','no_eligible_records'}:return
    from src.ui.executive.monitoring import reset_monitor
    reset_monitor()
    for k,v in zip(FILTER_KEYS,(result['filters']['marketing_id'],result['filters']['sector_id'])):st.session_state[k]=v
    st.session_state['monitor_scope']='Semua Pembiayaan'
    st.session_state['monitor_maturity']=key
    st.session_state['monitor_expected_publication']=result['publication']['publication_id']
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
