"""Decision-focused published snapshot presentation; no SQL or KPI formulas."""
from decimal import Decimal
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.ui.executive.layout import CATEGORIES,FILTER_KEYS,modern_shell_css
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
    npf = k['npf_percent']
    reference = f'Acuan umum NPF ≤ {percent(NPF_REFERENCE)}'
    if npf is not None:
        status, label = ('within', 'Dalam acuan') if npf <= NPF_REFERENCE else ('above', 'Di atas acuan')
        reference += (f'<span class="ps-reference ps-reference-{status}" '
                      f'title="Status memakai NPF sebelum pembulatan.">{label}</span>')
    notes = {
        'overdue_principal': f'{percent(ratio)} dari sisa pokok' if ratio is not None else 'Rasio dari sisa pokok belum tersedia',
        'npf_percent': reference,
    }
    specs=(('Kontrak aktif','active_contracts',number),
        ('Sisa pokok pembiayaan','outstanding_principal',compact_rupiah),
        ('Tunggakan pokok','overdue_principal',compact_rupiah),
        ('NPF','npf_percent',percent))
    rows=[]
    for label,key,formatter in specs:
        value=k[key];final=formatter(value)
        if value is None:markup='—'
        elif key=='npf_percent':markup=percent_markup(value,final)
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
    charts=[];k=result['kpis']
    for contracts in (True,False):
        field='contracts' if contracts else 'outstanding_principal'
        share='contract_share_percent' if contracts else 'outstanding_share_percent'
        total=k['active_contracts'] if contracts else k['outstanding_principal']
        total_text=number(total)+' kontrak' if contracts else rupiah(total)
        title='Jumlah kontrak per kolektibilitas' if contracts else 'Sisa pokok per kolektibilitas'
        rows=[]
        for row in result['composition']:
            code=row['code']
            if code=='UNKNOWN' and row['contracts']==0:continue
            label,color=CATEGORIES.get(code,CATEGORIES['UNKNOWN'])
            value=row[field];percentage=row[share]
            exact=number(value)+' kontrak' if contracts else rupiah(value)
            displayed=number(value) if contracts else compact_rupiah(value)
            tip=f'{label}: {exact}; {percent(percentage)} dari total {total_text} dalam filter yang sama.'
            width=max(Decimal(0),min(Decimal(100),percentage)) if percentage is not None else Decimal(0)
            visual=field+':'+code
            bar=f'<div data-bmt-stage-bar data-bmt-visual-key="{visual}" data-bmt-geometry="{value}|{width}" style="width:{width}%;background:{color}"></div>' if width>0 else ''
            rows.append('<div class="ps-bar-row" tabindex="0" data-category="'+escape(code)+'" data-value="'+str(value)+'" title="'+escape(tip,quote=True)+'" aria-label="'+escape(tip,quote=True)+'">'
                '<div class="ps-bar-label"><span><i style="background:'+color+'"></i>'+escape(label)+'</span><strong>'+escape(displayed)+' <small>· '+percent(percentage)+'</small></strong></div>'
                '<div class="bmt-track">'+bar+'</div></div>')
        if not total:rows.append('<p class="ps-unavailable">'+('Tidak ada kontrak dalam filter ini.' if contracts else 'Total sisa pokok nol; persentase nominal tidak tersedia.')+'</p>')
        charts.append('<article class="ps-chart"><h2>'+title+'</h2>'+''.join(rows)+
            '<div class="ps-axis"><span>'+('0 kontrak' if contracts else 'Rp0')+'</span><span>'+escape(total_text)+'</span></div></article>')
    entry=' data-bmt-stage-enter' if k['active_contracts'] else ''
    return '<section '+_scope(result,'summary-composition')+entry+' class="ps-composition" aria-label="Komposisi kolektibilitas"><h2>Komposisi kolektibilitas</h2><div class="ps-chart-grid">'+''.join(charts)+'</div></section>'


def open_monitoring(result,kind):
    page_guard('executive')
    categories = {'arrears': 'L', 'npf': 'NPF', 'unknown_arrears': 'UNKNOWN', 'review': None}
    if kind not in categories or not result.get('publication'):return
    from src.ui.executive.monitoring import reset_monitor
    selected=result['filters'].copy()
    reset_monitor()
    st.session_state.pop('_simulation_monitor_return',None)
    st.session_state[FILTER_KEYS[0]]=selected['marketing_id']
    st.session_state[FILTER_KEYS[1]]=selected['sector_id']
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
