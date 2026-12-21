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
    cards=''.join(
        f'<div data-bmt-stage-card data-bmt-visual-key="{idx}"><span>{label}</span>'
        f'<strong>{number_markup(value,number(value),places=0)}</strong><small>{escape(text)}</small></div>'
        for idx,(label,value,text) in enumerate(specs)
    )
    active_duration = (result.get('filters') or {}).get('duration')
    display_groups = result.get('context_duration_groups') if active_duration else result['duration_groups']
    if not display_groups:
        display_groups = result['duration_groups']
    avg_on_time = result.get('overall_on_time_percent', result.get('on_time_percent'))
    avg_late = result.get('overall_late_percent', result.get('late_percent'))
    avg_marker = (
        f'<span class="hi-avg-line" style="left:{avg_on_time:.4f}%" aria-hidden="true"></span>'
        if avg_on_time is not None else ''
    )
    stacks=[]
    for g in display_groups:
        count=g['contracts'];segments=[]
        is_focused = active_duration is not None and g['key'] == active_duration
        is_muted = active_duration is not None and g['key'] != active_duration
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
                label='' if is_muted else (percent(share) if share>=12 else '')
                segments.append(f'<span class="hi-segment {kind}" data-group="{g["key"]}" data-contracts="{value}" data-share="{share}" style="width:{share}%" aria-hidden="true">{label}</span>')
        # Empty groups still expose geometry identity to the controller, so
        # returning from zero after reset is recognized as a real data change.
        motion=' data-bmt-history-stack'
        geometry=f'{count}:{g["on_time"]}:{g["late"]}'
        chart=(''.join(segments)+avg_marker) if count else '<span class="hi-no-group">Tidak ada record layak</span>'
        stats = (('late-rate', 'Terlambat', percent(shares[1])),
                 ('median', 'Median hari terlambat', median),
                 ('records', 'Jumlah record', number(count)))
        metrics = ''.join(
            f'<div class="hi-stat hi-{kind}"><span class="hi-stat-label">{label}</span><strong>{value}</strong></div>'
            for kind, label, value in stats
        )
        row_cls = 'hi-group hi-group-focused' if is_focused else 'hi-group hi-group-muted' if is_muted else 'hi-group'
        state_attr = ' data-focus="active"' if is_focused else ' data-context="muted"' if is_muted else ''
        counts_html = '' if is_muted else f'<div class="hi-group-counts">{number(g["on_time"])} tepat waktu · {number(g["late"])} terlambat</div>'
        stacks.append(f'''<div class="{row_cls}"{state_attr}>
          <strong class="hi-group-label">{escape(g['label'])}</strong>
          <div class="hi-group-track">
            {counts_html}
            <div class="hi-stacked" data-group="{g['key']}" data-denominator="{count}" data-bmt-geometry="{geometry}"
                 {motion} tabindex="0" role="img" aria-label="{escape(detail)}" title="{escape(detail)}">{chart}</div>
          </div>
          {metrics}
        </div>''')
    avg_legend = (
        f'<span><i class="hi-avg-swatch" aria-hidden="true"></i>Rata-rata terlambat {percent(avg_late)}</span>'
        if avg_on_time is not None and avg_late is not None else ''
    )
    context_note = (
        '<p class="hi-focus-note">Menyorot durasi terpilih; kelompok lain ditampilkan sebagai konteks cakupan tahun dan nominal yang sama (arahkan kursor untuk rincian).</p>'
        if active_duration else ''
    )
    return f'''<div class="hi-root" data-bmt-motion="historical" {scope_attributes(result,'Evaluasi Pembiayaan Selesai')}>
<section class="hi-summary" aria-label="Ringkasan historis"><div class="hi-kpis">{cards}</div><div class="hi-scope">Sumber: {number(q['source_rows'])} record · Identitas kontrak unik belum tersedia · Dalam cakupan filter: {number(q['in_scope'])} record · Di luar filter: {number(q['excluded_filters'])} · Cakupan tidak dapat ditentukan: {number(q['unassignable_filters'])}</div></section>
<section class="hi-panel hi-chart"><header><h3>Penyelesaian Menurut Durasi Kontrak</h3><div class="hi-legend"><span><i class="hi-on"></i>Tepat waktu</span><span><i class="hi-late"></i>Terlambat</span>{avg_legend}</div></header>{context_note}
<div class="hi-chart-columns" aria-hidden="true">
  <span>Durasi</span><div class="hi-stack-axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
  <span>Terlambat</span><span>Median hari terlambat</span><span>Jumlah record</span>
</div>
<div class="hi-groups">{''.join(stacks)}</div><footer>Terlambat berarti selesai setelah jatuh tempo tercatat. Persentase memakai jumlah record layak per kelompok. Median memakai record terlambat. Garis putus-putus menandai rata-rata keseluruhan cakupan.</footer></section></div>'''
