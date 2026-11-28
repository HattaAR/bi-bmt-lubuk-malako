"""Historical referensi desain UI, computed from one service result."""
from html import escape
from decimal import Decimal,localcontext
import streamlit as st
from src.ui.shared.formatters import number, percent
from src.ui.executive.motion import number_markup,scope_attributes

KEYS=('historical_year','historical_duration','historical_nominal')


def reset_historical():
    for key in KEYS:st.session_state[key]=None


def _days(value):
    return number(value, 1 if value is not None and value % 1 else 0)


def analysis_html(result):
    n=result['contracts'];on=result['on_time'];late=result['late'];q=result['quality']
    specs=(('Layak dianalisis',n,'record bertanggal valid'),
           ('Tepat waktu',on,percent(result['on_time_percent'])+' dari record layak'),
           ('Terlambat',late,percent(result['late_percent'])+' dari record layak'),
           ('Dikecualikan',q['excluded_dates'],'record bertanggal tidak layak'))
    cards=''.join(f'<div><span>{label}</span><strong>{number_markup(value,number(value),places=0)}</strong><small>{escape(text)}</small></div>' for label,value,text in specs)
    stacks=[]
    for g in result['duration_groups']:
        count=g['contracts'];segments=[]
        # Display geometry only: the service's group denominator/rate is retained.
        with localcontext() as ctx:
            ctx.prec=50
            shares=(Decimal(100)-g['late_percent'],g['late_percent']) if count else (None,None)
        median = '—' if g['median_late_days'] is None else _days(g['median_late_days'])+' hari'
        detail=(f'{g["label"]}: {number(count)} record layak, tepat waktu {number(g["on_time"])} dari {number(count)} '
                f'({percent(shares[0])}), terlambat {number(g["late"])} dari {number(count)} ({percent(shares[1])}). '
                f'Median hari terlambat: {median}.')
        for kind,value,share in zip(('hi-on','hi-late'),(g['on_time'],g['late']),shares):
            if value>0:
                label=percent(share) if share>=12 else ''
                segments.append(f'<span class="hi-segment {kind}" data-group="{g["key"]}" data-contracts="{value}" data-share="{share}" style="width:{share}%" aria-hidden="true">{label}</span>')
        # Empty groups still expose geometry identity to the controller, so
        # returning from zero after reset is recognized as a real data change.
        motion=' data-bmt-history-stack'
        geometry=f'{count}:{g["on_time"]}:{g["late"]}'
        chart=''.join(segments) if count else '<span class="hi-no-group">Tidak ada record layak</span>'
        stats = (('late-rate', 'Terlambat', percent(shares[1])),
                 ('median', 'Median hari terlambat', median),
                 ('records', 'Record layak', 'n=' + number(count)))
        metrics = ''.join(
            f'<div class="hi-stat hi-{kind}"><span class="hi-stat-label">{label}</span><strong>{value}</strong></div>'
            for kind, label, value in stats
        )
        stacks.append(f'''<div class="hi-group">
          <strong class="hi-group-label">{escape(g['label'])}</strong>
          <div class="hi-group-track">
            <div class="hi-group-counts">{number(g['on_time'])} tepat waktu · {number(g['late'])} terlambat</div>
            <div class="hi-stacked" data-group="{g['key']}" data-denominator="{count}" data-bmt-geometry="{geometry}"
                 {motion} tabindex="0" role="img" aria-label="{escape(detail)}" title="{escape(detail)}">{chart}</div>
          </div>
          {metrics}
        </div>''')
    return f'''<div class="hi-root" data-bmt-motion="historical" {scope_attributes(result,'Evaluasi Pembiayaan Selesai')}>
<section class="hi-summary" aria-label="Ringkasan historis"><div class="hi-kpis">{cards}</div><div class="hi-scope">Sumber: {number(q['source_rows'])} record · Identitas kontrak unik belum tersedia · Dalam cakupan filter: {number(q['in_scope'])} record · Di luar filter: {number(q['excluded_filters'])} · Cakupan tidak dapat ditentukan: {number(q['unassignable_filters'])}</div></section>
<section class="hi-panel hi-chart"><header><h2>Penyelesaian Menurut Durasi Kontrak</h2><div class="hi-legend"><span><i class="hi-on"></i>Tepat waktu</span><span><i class="hi-late"></i>Terlambat</span></div></header>
<div class="hi-chart-columns" aria-hidden="true">
  <span>Durasi</span><div class="hi-stack-axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
  <span>Terlambat</span><span>Median hari terlambat</span><span>Record layak</span>
</div>
<div class="hi-groups">{''.join(stacks)}</div><footer>Terlambat berarti selesai setelah jatuh tempo tercatat. Persentase memakai jumlah record layak (n) per kelompok. Median memakai record terlambat.</footer></section></div>'''
