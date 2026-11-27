"""Concentration decision page: two complementary distributions, no duplicate table."""
from decimal import Decimal
from html import escape
import streamlit as st
from src.auth.ui import page_guard
from src.services.concentration_groups import DIMENSIONS
from src.ui.executive.layout import FILTER_KEYS,filters
from src.ui.shared.formatters import number,rupiah,compact_rupiah,percent
from src.ui.shared.paths import ROOT
from src.ui.executive.motion import motion_scope,stage_attributes


def controls(context):
    # Keep unknown source labels selectable without a blank dropdown entry.
    display=dict(context,**{key:[dict(row,label=row['label'] or 'Tidak diketahui') for row in context[key]] for key in ('marketing','sectors')})
    filters(display)


def summary_html(result):
    t=result['totals']
    empty=(' data-bmt-stage-empty '+stage_attributes(result,'Konsentrasi Portofolio','concentration-empty')) if result['status']=='empty_selection' else ''
    return '<div class="ca-summary"'+empty+' data-concentration-scope="'+motion_scope(result)+'"><strong>'+number(t['contracts'])+' kontrak</strong><span>Sisa pokok <b>'+rupiah(t['outstanding_principal'])+'</b></span><span>Tunggakan pokok <b>'+rupiah(t['overdue_principal'])+'</b></span></div>'


def _pct(value):return percent(value) if value is not None else '— (penyebut nol atau nominal tidak tersedia)'


def charts_html(result,dimension):
    groups=result['dimensions'][dimension]
    panels=[]
    for field,title in (('outstanding_principal','Distribusi sisa pokok'),('overdue_principal','Tunggakan pokok per kelompok')):
        maximum=max((g[field] for g in groups if g[field] is not None),default=Decimal(0))
        rows=[]
        for g in groups:
            value=g[field]
            width=value/maximum*100 if value is not None and maximum>0 else Decimal(0)
            if field=='outstanding_principal':
                detail='Porsi dari total sisa pokok: '+_pct(g['outstanding_share_percent'])+'.'
                metrics=(percent(g['outstanding_share_percent']),)
            else:
                detail='Porsi dari total tunggakan: '+_pct(g['arrears_contribution_percent'])+'. Rasio terhadap sisa pokok kelompok: '+_pct(g['arrears_ratio_percent'])+'.'
                contribution, ratio = g['arrears_contribution_percent'], g['arrears_ratio_percent']
                metrics=(
                    percent(contribution)+' dari total tunggakan' if contribution is not None else 'Porsi total tunggakan tidak tersedia',
                    'Rasio '+percent(ratio)+' terhadap sisa pokok kelompok' if ratio is not None else 'Rasio tidak tersedia',
                )
            tip=g['label']+'; '+number(g['contracts'])+' kontrak; '+rupiah(value)+'. '+detail
            annotations=''.join(f'<small>{escape(metric)}</small>' for metric in metrics)
            rows.append('<div class="ca-row" tabindex="0" data-group="'+escape(g['key'],quote=True)+'" data-amount="'+escape(str(value),quote=True)+'" data-count="'+str(g['contracts'])+'" title="'+escape(tip,quote=True)+'" aria-label="'+escape(tip,quote=True)+'"><div class="ca-label"><span>'+escape(g['label'])+'</span><b>'+compact_rupiah(value)+'</b></div><div class="ca-track"><i data-bmt-stage-bar data-bmt-visual-key="'+escape(g['key'],quote=True)+'" data-bmt-geometry="'+str(value)+'|'+str(width)+'" style="width:'+str(width)+'%"></i></div><div class="ca-metrics">'+annotations+'</div></div>')
        note='<p>Tidak ada tunggakan pokok tercatat. Porsi tidak dapat dihitung.</p>' if field=='overdue_principal' and result['totals'][field]==0 else ''
        scoped=dict(result,group_by=dimension,metric=field)
        panels.append('<article class="ca-panel" data-chart="'+field+'" data-bmt-stage-enter '+stage_attributes(scoped,'Konsentrasi Portofolio','concentration-'+dimension+'-'+field)+'><h2>'+title+'</h2>'+note+''.join(rows)+'<div class="ca-axis"><span>Rp0</span><span>'+compact_rupiah(maximum)+'</span></div></article>')
    return '<section class="ca-charts" data-dimension="'+dimension+'">'+''.join(panels)+'</section>'


def open_monitoring(result,dimension):
    page_guard('executive')
    # Read latest widget state in the callback, never a previously rendered option.
    key=st.session_state.get('concentration_selected_group')
    if not any(g['key']==key for g in result['dimensions'][dimension]):return
    from src.ui.executive.monitoring import reset_monitor
    reset_monitor()
    for field,value in zip(FILTER_KEYS,(result['filters']['marketing_id'],result['filters']['sector_id'])):st.session_state[field]=value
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
            st.html(charts_html(result,dimension))
            groups=result['dimensions'][dimension];labels={g['key']:g['label'] for g in groups}
            if st.session_state.get('concentration_selected_group') not in labels:
                # Explicit replacement also updates the live native widget.
                # Deleting the key alone leaves its old frontend value alive
                # when a filter removes that group on the same page.
                st.session_state['concentration_selected_group']=next(iter(labels))
            with st.container(key='concentration_drilldown',horizontal=True,vertical_alignment='bottom'):
                st.selectbox('Kelompok untuk diperiksa',list(labels),format_func=labels.get,key='concentration_selected_group')
                st.button('Lihat pembiayaan',on_click=open_monitoring,args=(result,dimension),type='primary')
