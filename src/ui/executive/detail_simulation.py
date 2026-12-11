"""Session-local detail scenario, using the existing monthly principal engine."""
import streamlit as st
from datetime import date
from src.auth.ui import page_guard,protected_action
from src.auth.actions import simulate_monitoring_principal
from src.ui.executive.monitoring import rupiah_clean

KEYS=dict(monitor_sim_months=12,monitor_sim_start=None,monitor_sim_unit=None,
          monitor_sim_result=None,monitor_sim_context=None)


def signature(publication,row,months,start,unit):
    return (publication['publication_id'],publication['dataset_version_id'],row['financing_code'],
            row['outstanding_principal'],months,start,unit)


def invalidate():st.session_state['monitor_sim_result']=None


def reset():
    for key,value in KEYS.items():st.session_state[key]=value


def render(context):
    page_guard('executive')
    row=context['detail'];p=context['publication']
    identity=signature(p,row,None,None,None)
    for key,value in KEYS.items():st.session_state.setdefault(key,value)
    if st.session_state['monitor_sim_context']!=identity:
        reset();st.session_state['monitor_sim_context']=identity
    with st.expander('Simulasi pokok',key='monitor_sim_expander',on_change='rerun') as panel:
        if not panel.open:return
        st.caption('Simulasi pokok saja. Jadwal resmi dan akad tetap berlaku.')
        st.write('Sisa pokok sumber: **'+rupiah_clean(row['outstanding_principal'])+'**')
        st.caption('Periode bulanan adalah asumsi skenario.')
        st.selectbox('Periode skenario',[None,'monthly'],key='monitor_sim_unit',
            placeholder='Pilih asumsi periode',
            format_func=lambda v:'Pilih asumsi periode' if v is None else 'Bulanan — asumsi skenario',on_change=invalidate)
        a,b=st.columns(2)
        with a:st.number_input('Jumlah periode skenario (bulan)',min_value=1,max_value=36,step=1,key='monitor_sim_months',on_change=invalidate)
        with b:st.date_input('Pembayaran skenario pertama',value=None,key='monitor_sim_start',format='DD/MM/YYYY',
                            min_value=date(1900,1,1),max_value=date(9999,12,31),on_change=invalidate)
        current=signature(p,row,st.session_state['monitor_sim_months'],st.session_state['monitor_sim_start'],st.session_state['monitor_sim_unit'])
        stored=st.session_state['monitor_sim_result']
        if stored and stored['signature']!=current:invalidate();stored=None
        buttons=st.columns(2)
        with buttons[0]:clicked=st.button('Hitung simulasi pokok',key='monitor_sim_calculate',type='primary')
        with buttons[1]:st.button('Reset skenario',key='monitor_sim_reset',on_click=reset)
        if clicked:
            page_guard('executive')
            if current[-1]!='monthly' or current[-2] is None:
                invalidate();stored=None;st.warning('Pilih periode skenario dan isi tanggal pembayaran pertama.')
            else:
                outcome=protected_action(simulate_monitoring_principal,detail_code=row['financing_code'],
                    expected_publication_id=p['publication_id'],months=current[-3],start_date=current[-2],period_unit=current[-1])
                if outcome['status']!='available':
                    invalidate();stored=None;st.warning('Versi pembiayaan berubah. Tutup detail dan pilih ulang.')
                else:
                    stored=dict(signature=current,**outcome);st.session_state['monitor_sim_result']=stored
        if stored:
            from src.ui.executive.simulation import schedule_html,comparison_html
            from src.ui.executive.motion import stage_attributes
            r=stored['result']
            attributes=stage_attributes(dict(publication=p,filters=dict(signature=current)),'Pemantauan Pembiayaan','detail-simulation-result')
            st.html('<section class="pm-simulation-result" data-bmt-result-enter '+attributes+'><h3>Hasil simulasi pokok</h3><p>Pembayaran reguler per bulan: <strong>'+rupiah_clean(r['regular_principal'])+'</strong></p><p>Pembayaran terakhir: '+rupiah_clean(r['last_principal'])+' · Total pokok: '+rupiah_clean(r['total_principal'])+'</p></section>')
            if r['status']=='zero_outstanding':st.info('Sisa pokok nol; pembayaran pokok skenario seluruhnya nol.')
            st.caption('Pembayaran reguler dibulatkan turun ke Rp0,01; sisa dibayar pada periode terakhir. Kalender mengikuti aturan akhir bulan layanan simulasi.')
            with st.expander('Alternatif skenario bulanan'):
                st.html(comparison_html(stored['alternatives'],publication=p,motion_page='Pemantauan Pembiayaan'))
            st.html(schedule_html(r))
