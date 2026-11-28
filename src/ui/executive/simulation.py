"""Native simulation controls and referensi desain UI presentation."""
from html import escape
from datetime import date
from decimal import Decimal,localcontext
import streamlit as st
from src.auth.ui import page_guard
from src.ui.shared.paths import ROOT
from src.ui.shared.formatters import number, rupiah, percent,compact_rupiah
from src.ui.executive.layout import MONITOR_FILTERS
from src.ui.executive.monitoring import badge
from src.ui.executive.motion import scope_attributes

DEFAULTS=dict(sim_code=None,sim_search='',sim_expected_publication=None,sim_months=12,sim_month_slider=12,sim_start=None,sim_result=None)
_STEP_VIEW=st.components.v2.component('simulation_step_view',html='<div class="sm-step-host"></div>',
    js=(ROOT/'assets/js/simulation_step.js').read_text(encoding='utf-8'),isolate_styles=False)


def initialize():
    for key,value in DEFAULTS.items():st.session_state.setdefault(key,value)


def invalidate():st.session_state['sim_result']=None


def search_changed():
    invalidate();st.session_state['sim_code']=None;st.session_state['sim_expected_publication']=None


def contract_changed():
    invalidate();st.session_state['sim_expected_publication']=st.session_state.get('_sim_choice_publication')


def months_changed():
    st.session_state['sim_month_slider']=st.session_state['sim_months'];invalidate()


def slider_changed():
    st.session_state['sim_months']=st.session_state['sim_month_slider'];invalidate()


def reset_scenario():
    for key in ('sim_months','sim_month_slider','sim_start','sim_result'):st.session_state[key]=DEFAULTS[key]


def open_from_monitoring(result):
    page_guard('executive')
    # Widget keys are cleaned when their owning page is unmounted. Preserve the
    # explicit detail return context separately, and consume it once on return.
    keys=('monitor_scope','monitor_search','monitor_category','monitor_condition',
          'monitor_sort','monitor_page_size','monitor_page','monitor_detail',
          'monitor_expected_publication',*MONITOR_FILTERS)
    st.session_state['_simulation_monitor_return']={k:st.session_state[k] for k in keys if k in st.session_state}
    for key,value in DEFAULTS.items():st.session_state[key]=value
    st.session_state['sim_code']=result['detail']['financing_code']
    st.session_state['sim_expected_publication']=result['publication']['publication_id']
    st.switch_page(ROOT/'pages/executive/simulation.py')


def contract_html(row):
    values=(('Kode',escape(row['financing_code'])),('Marketing',escape(row['marketing_name'] or 'Belum terpetakan')),
            ('Kolektibilitas',badge(row['collectibility_code'])),('Outstanding Pokok',rupiah(row['outstanding_principal'])),
            ('Tunggakan Pokok',rupiah(row['overdue_principal'])))
    return '<div class="sm-contract">'+''.join('<div><span>'+k+'</span><strong>'+v+'</strong></div>' for k,v in values)+'</div><p class="sm-muted">Tunggakan pokok merupakan bagian outstanding pokok dan tidak dijumlahkan kembali.</p>'


def _scenario_attributes(result,publication,code=None):
    return scope_attributes({'publication':publication,'filters':dict(code=code,months=result['months'],
        start=result['start_date'],principal=result['principal'])},'Simulasi Jadwal')+' data-bmt-motion="simulation"'


def result_html(result,*,publication=None,code=None):
    attributes=_scenario_attributes(result,publication,code)
    return f'''<section {attributes} class="sm-result"><header><h2>Hasil Skenario</h2><span>Skenario aktif</span></header><div class="sm-estimate"><span>Estimasi Pokok per Bulan</span><p><strong>{rupiah(result['regular_principal'])}</strong><small>/ bulan ({result['months']} periode)</small></p></div><div class="sm-result-grid"><div><span>Pokok Dihitung</span><b>{rupiah(result['principal'])}</b></div><div><span>Jangka Waktu</span><b>{result['months']} bulan</b></div><div><span>Total Pokok Skenario</span><b>{rupiah(result['total_principal'])}</b></div></div><p class="sm-muted">Pembayaran terakhir: {rupiah(result['last_principal'])}. Pertama: {result['start_date']:%d-%m-%Y}.</p><div class="sm-warning">Belum mencakup margin, denda, dan biaya. Hasil merupakan simulasi pembayaran pokok, bukan persetujuan penjadwalan kembali.</div></section>'''


def comparison_html(rows,*,publication=None,motion_page='Simulasi Jadwal'):
    body=[]
    for row in rows:
        label=' <span class="sm-tag">Skenario Terpilih</span>' if row['selected'] else ''
        body.append(f'<tr data-selected="{str(row["selected"]).lower()}"><td>{row["months"]} bulan{label}</td><td>{rupiah(row["regular_principal"])}</td><td><span class="sm-relative">{percent(row["relative_percent"])}<i><b data-bmt-static style="width:{row["relative_percent"] or 0}%"></b></i></span></td><td>{rupiah(row["total_principal"])}</td></tr>')
    attributes=scope_attributes({'publication':publication},motion_page)
    return '<div '+attributes+' class="sm-table-scroll"><table><thead><tr><th>Jangka Waktu Skenario</th><th>Pokok Reguler per Bulan</th><th>Beban Relatif Bulanan</th><th>Total Pokok</th></tr></thead><tbody>'+''.join(body)+'</tbody></table></div><p class="sm-muted">Beban relatif memakai rata-rata pokok sebelum pembulatan, dibanding alternatif bulanan terbesar pada tabel ini. Bukan penghematan terhadap akad lama. Pembayaran terakhir menyesuaikan sisa pokok.</p>'


def schedule_html(result):
    rows=''.join(f'<tr><td>Bulan ke-{r["period"]}</td><td>{r["date"]:%d-%m-%Y}</td><td>{rupiah(r["principal"])}</td><td>{rupiah(r["balance"])}</td></tr>' for r in result['schedule'])
    return f'<div class="sm-table-scroll sm-schedule"><table><thead><tr><th>Periode</th><th>Tanggal Skenario</th><th>Pembayaran Pokok</th><th>Sisa Pokok</th></tr></thead><tbody>{rows}</tbody><tfoot><tr><th>Total</th><td>—</td><td>{rupiah(result["total_principal"])}</td><td>Rp0,00</td></tr></tfoot></table></div>'


def step_points(result):
    """Copy service balances only; reject incomplete/invalid presentation data."""
    if not result:return []
    try:
        schedule=result['schedule'];principal=result['principal'];months=result['months']
        if result['status'] not in {'available','zero_outstanding'} or not schedule or len(schedule)!=months:return []
        if not isinstance(principal,Decimal) or not principal.is_finite() or principal<0:return []
        if type(result['start_date']) is not date or schedule[0]['date']!=result['start_date']:return []
        previous=principal
        for index,row in enumerate(schedule):
            if row['period']!=index+1 or type(row['date']) is not date:return []
            for key in ('principal','balance'):
                if not isinstance(row[key],Decimal) or not row[key].is_finite() or row[key]<0:return []
            if row['balance']>principal:return []
            if row['balance']>previous:return []
            previous=row['balance']
        if schedule[-1]['balance']!=0 or sum((r['principal'] for r in schedule),Decimal(0))!=principal:return []
        return [dict(period=0,date=result['start_date'],principal=Decimal(0),balance=principal,before_payment=True),
                *(dict(row,before_payment=False) for row in schedule)]
    except (KeyError,TypeError,ValueError):return []


def step_chart_html(result,*,publication=None,code=None):
    points=step_points(result)
    if not points:return ''
    principal=result['principal'];months=result['months'];positions=[]
    with localcontext() as context:
        context.prec=50
        domain=principal if principal>0 else Decimal(1) # geometry only, never an invented balance
        for point in points:
            positions.append((Decimal(point['period'])/months*1000,(1-point['balance']/domain)*1000))
    path=f'M {positions[0][0]:.8f} {positions[0][1]:.8f}'
    for x,y in positions[1:]:path+=f' H {x:.8f} V {y:.8f}'
    markers=[]
    for point,(x,y) in zip(points,positions):
        event='Awal sebelum pembayaran pertama' if point['before_payment'] else f'Periode {point["period"]}, setelah pembayaran'
        tooltip=f'{event}; tanggal {point["date"]:%d-%m-%Y}; pembayaran pokok {rupiah(point["principal"])}; sisa pokok {rupiah(point["balance"])}.'
        markers.append(f'<span class="sm-step-point" tabindex="0" role="img" data-period="{point["period"]}" data-date="{point["date"]}" data-payment="{point["principal"]}" data-balance="{point["balance"]}" aria-label="{escape(tooltip)}" title="{escape(tooltip)}" style="left:{x/10}%;top:{y/10}%"><i aria-hidden="true"></i></span>')
    stride=max(1,(months+5)//6);ticks=sorted({0,months,*range(stride,months,stride)})
    labels=''.join(f'<span style="left:{Decimal(i)/months*100}%">{"Awal" if i==0 else "P"+str(i)}</span>' for i in ticks)
    levels=(0,1,2,3,4) if principal else (0,)
    axis=''.join(f'<span style="bottom:{i*25}%" title="{rupiah(principal*Decimal(i)/4)}">{compact_rupiah(principal*Decimal(i)/4)}</span>' for i in levels)
    grid=''.join(f'<i style="bottom:{i*25}%"></i>' for i in (0,1,2,3,4))
    return f'''<section class="sm-step" {_scenario_attributes(result,publication,code)}><h2>Sisa Pokok dalam Skenario</h2><p class="sm-muted">Awal: sebelum pembayaran pertama. P1 dan seterusnya: saldo setelah pembayaran; bukan transaksi aktual.</p><div class="sm-step-plot"><div class="sm-step-y">{axis}</div><div class="sm-step-grid" aria-hidden="true">{grid}</div><div class="sm-step-canvas" data-bmt-simulation-step><svg viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true"><path class="sm-step-line" d="{path}" fill="none" vector-effect="non-scaling-stroke"/></svg>{''.join(markers)}</div><div class="sm-step-x">{labels}</div></div><p class="sm-chart-caption">P = periode bulanan skenario. Tanggal dan nominal tepat tersedia pada tooltip dan tabel.</p></section>'''


def render_step_chart(result,*,publication=None,code=None):
    html=step_chart_html(result,publication=publication,code=code)
    if html:_STEP_VIEW(data={'html':html},key='simulation_step_view')
