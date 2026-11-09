"""Historical referensi desain UI, computed from one service result."""
from html import escape
from decimal import Decimal,localcontext
import streamlit as st
from src.ui.shared.formatters import number, percent
from src.ui.executive.motion import number_markup,scope_attributes

KEYS=('historical_year','historical_duration','historical_nominal')


def reset_historical():
    for key in KEYS:st.session_state[key]=None


def analysis_html(result):
    n=result['contracts'];on=result['on_time'];late=result['late'];q=result['quality']
    specs=(('Layak dianalisis',n,'record bertanggal valid'),
           ('Tepat waktu',on,percent(result['on_time_percent'])+' dari record layak'),
           ('Terlambat',late,percent(result['late_percent'])+' dari record layak'),
           ('Dikecualikan',q['excluded_dates'],'record bertanggal tidak layak'))
    cards=''.join(f'<div><span>{label}</span><strong>{number_markup(value,number(value),places=0)}</strong><small>{escape(text)}</small></div>' for label,value,text in specs)
    stacks=[];rows=[]
    for g in result['duration_groups']:
        count=g['contracts'];segments=[]
        # Display geometry only: the service's group denominator/rate is retained.
        with localcontext() as ctx:
            ctx.prec=50
            shares=(Decimal(100)-g['late_percent'],g['late_percent']) if count else (None,None)
        detail=(f'{g["label"]}: {number(count)} record layak; tepat waktu {number(g["on_time"])} dari {number(count)} '
                f'({percent(shares[0])}); terlambat {number(g["late"])} dari {number(count)} ({percent(shares[1])}).')
        for kind,value,share in zip(('hi-on','hi-late'),(g['on_time'],g['late']),shares):
            if value>0:
                label=percent(share) if share>=12 else ''
                segments.append(f'<span class="hi-segment {kind}" data-group="{g["key"]}" data-contracts="{value}" data-share="{share}" style="width:{share}%" aria-hidden="true">{label}</span>')
        # Empty groups still expose geometry identity to the controller, so
        # returning from zero after reset is recognized as a real data change.
        motion=' data-bmt-history-stack'
        geometry=f'{count}:{g["on_time"]}:{g["late"]}'
        chart=''.join(segments) if count else '<span class="hi-no-group">Tidak ada record layak</span>'
        stacks.append(f'<div class="hi-group"><div class="hi-group-label"><strong>{escape(g["label"])}</strong><span>{number(g["on_time"])} tepat waktu · {number(g["late"])} terlambat <b>n={number(count)}</b></span></div><div class="hi-stacked" data-group="{g["key"]}" data-denominator="{count}" data-bmt-geometry="{geometry}"{motion} tabindex="0" role="img" aria-label="{escape(detail)}" title="{escape(detail)}">{chart}</div></div>')
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in (escape(g['label']),number(count),number(g['on_time']),number(g['late']),percent(g['late_percent'])))+'</tr>')
    return f'''<div class="hi-root" data-bmt-motion="historical" {scope_attributes(result,'Analisis Historis')}>
<section class="hi-summary" aria-label="Ringkasan historis"><div class="hi-kpis">{cards}</div><div class="hi-scope">Sumber: {number(q['source_rows'])} record · Identitas kontrak unik belum tersedia; hitungan berbasis record. Dalam cakupan filter: {number(q['in_scope'])} record · Di luar filter: {number(q['excluded_filters'])} · Cakupan tidak dapat ditentukan: {number(q['unassignable_filters'])}</div></section>
<section class="hi-panel hi-chart"><header><div><h2>Penyelesaian Menurut Durasi Kontrak</h2><p>Proporsi tepat waktu dan terlambat dari record layak pada masing-masing kelompok.</p></div><div class="hi-legend"><span><i class="hi-on"></i>Tepat waktu</span><span><i class="hi-late"></i>Terlambat</span></div></header><div class="hi-stack-axis" aria-hidden="true"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div><div class="hi-groups">{''.join(stacks)}</div><footer>Penyebut setiap batang adalah n pada kelompok tersebut; kelompok kosong tidak diberi persentase. Periode filter mengikuti tahun realisasi, bukan tahun penyelesaian.</footer></section>
<section class="hi-panel hi-duration"><header><div><h2>Rincian Durasi Kontrak</h2><p>Nilai lengkap dari snapshot dan filter historis yang sama.</p></div></header><div class="hi-table-scroll" tabindex="0" role="region" aria-label="Pola penyelesaian menurut durasi"><table><thead><tr><th scope="col">Durasi Kontrak</th><th scope="col">Record Layak</th><th scope="col">Tepat Waktu</th><th scope="col">Terlambat</th><th scope="col">Proporsi Terlambat</th></tr></thead><tbody>{''.join(rows)}</tbody><tfoot><tr><th>Total</th><td>{number(n)}</td><td>{number(on)}</td><td>{number(late)}</td><td>{percent(result['late_percent'])}</td></tr></tfoot></table></div></section></div>'''
