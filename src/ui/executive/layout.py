"""Executive sidebar, header, filters and stylesheet from referensi desain UI."""
from collections import Counter
from html import escape
import streamlit as st
from src.ui.shared.assets import asset_text,asset_uri
from src.ui.shared.paths import ROOT
from src.ui.shared.design import font_face_css, workspace_css
from src.ui.shared.formatters import number, rupiah
CATEGORIES = {"L": ("Lancar", "#134e2a"), "KL": ("Kurang Lancar", "#F59E0B"), "D": ("Diragukan", "#F97316"), "M": ("Macet", "#F43F5E"), "UNKNOWN": ("Tidak dikenali", "#64748B")}
SUMMARY_FILTERS = ('summary_marketing', 'summary_sector')
MONITOR_FILTERS = ('monitor_marketing', 'monitor_sector')
MATURITY_FILTERS = ('maturity_marketing', 'maturity_sector')
CONCENTRATION_FILTERS = ('concentration_marketing', 'concentration_sector')
MARKETING_FILTERS = ('marketing_filter_marketing', 'marketing_filter_sector')

def modern_shell_css():
    """Approved opt-in shell; other executive pages and login keep their styling."""
    return asset_text(ROOT/'assets/css/executive_modern_shell.css')

def load_styles():
    st.html('<style>'+font_face_css()+workspace_css()+asset_text(ROOT/'assets/css/executive.css')+'</style>')

def executive_sidebar(principal, on_logout,active_title='Ringkasan Portofolio'):
    with st.sidebar, st.container(key='executive_sidebar', gap=None):
        logo=asset_uri(ROOT/'assets/logo-sm.png','image/png')
        st.html(f'<div class="bmt-brand"><img src="{logo}" width="40" height="40" style="width:40px;height:40px;object-fit:contain" alt="Logo BMT"><div><strong>BI BMT Lubuk Malako</strong><span>Pimpinan / Eksekutif</span></div></div>')
        search = st.text_input('Cari menu', placeholder='Cari menu & laporan…', icon=':material/search:', label_visibility='collapsed', key='executive_menu_search')
        sections=(('primary','NAVIGASI UTAMA',(('home','Ringkasan Portofolio','dashboard'),('monitoring','Pemantauan Pembiayaan','warning'),('maturity','Jatuh Tempo Pembiayaan','event'),('concentration','Konsentrasi Portofolio','pie_chart'),('marketing','Portofolio Marketing','groups'),('historical','Evaluasi Pembiayaan Selesai','monitoring'))),
                  ('help','BANTUAN',(('methodology','Panduan Membaca Dashboard','help'),)))
        for section,heading,links in sections:
            with st.container(key='executive_'+section+'_heading',gap=None):
                st.html('<p class="bmt-nav-group">'+heading+'</p>')
            for key,title,icon in links:
                if search.strip().casefold() not in title.casefold():continue
                with st.container(key='executive_'+key+'_link',gap=None):
                    if title==active_title:
                        with st.container(key='executive_current_nav',gap=None):
                            st.page_link(ROOT/f'pages/executive/{key}.py',label=title,icon=f':material/{icon}:')
                    else:st.page_link(ROOT/f'pages/executive/{key}.py',label=title,icon=f':material/{icon}:')
        if 'admin' in principal.roles:
            st.caption('PENGELOLAAN DATA')
            st.page_link(ROOT / 'pages/admin/upload.py', label='Unggah & validasi', icon=':material/upload:')
            st.page_link(ROOT / 'pages/admin/history.py', label='Riwayat unggahan', icon=':material/history:')
        with st.container(key='executive_account'):
            profile, action = st.columns([5,1], vertical_alignment='center', gap='small')
            with profile:
                st.html(f'<div class="bmt-account"><span class="bmt-avatar">{escape(principal.display_name[:2].upper())}</span><div><strong>{escape(principal.display_name)}</strong><small>BMT Lubuk Malako</small></div></div>')
            with action:
                st.button('Keluar', icon=':material/logout:', on_click=on_logout, help='Keluar dari sesi', width='content')

def filter_args(keys):
    return dict(marketing_id=st.session_state.get(keys[0]), sector_id=st.session_state.get(keys[1]))


def reset_filters(keys, on_reset=None):
    for key in keys:
        st.session_state[key] = None
    if on_reset is not None:
        on_reset()


def dimension_filter(label, options, key, *, on_change=None):
    labels = {row['id']: (row['label'] or '').strip() or 'Tidak diketahui' for row in options}
    counts = Counter(labels.values())
    labels = {identifier: (f'{label} · #{identifier}' if counts[label] > 1 else label) for identifier,label in labels.items()}
    if st.session_state.get(key) not in {None, *labels}:
        st.session_state[key] = None
        if on_change:on_change()
        st.rerun()
    return st.selectbox(label, [None, *labels], key=key, placeholder='Semua ' + label,
                       on_change=on_change, persist_state='session',
                       format_func=lambda value: 'Semua ' + label if value is None else labels[value])

def filters(context, keys, *, on_reset=None):
    with st.container(key='executive_filters', border=True):
        columns = st.columns([1, 1, 1], vertical_alignment='center')
        for column, label, options, key in zip(columns, ('Marketing','Sektor'), (context['marketing'],context['sectors']), keys):
            with column:
                dimension_filter(label, options, key)
        with columns[2]:
            st.button('Reset filter', on_click=reset_filters, args=(keys, on_reset), width='content', icon=':material/restart_alt:')


def kpi_rupiah_html(value):
    formatted = rupiah(value)
    if ',' not in formatted:
        return escape(formatted)
    whole, frac = formatted.rsplit(',', 1)
    return f'{escape(whole)}<span class="bmt-kpi-dec">,{escape(frac)}</span>'


def portfolio_metrics_html(totals, *, active=False, animate=False):
    unit = 'kontrak aktif' if active else 'kontrak'
    out = totals["outstanding_principal"]
    overdue = totals["overdue_principal"]
    if animate:
        from src.ui.executive.motion import number_markup
        contracts_val = totals["contracts"]
        contracts_html = (
            number_markup(contracts_val, f'{number(contracts_val)} {unit}', places=0, suffix=' ' + unit)
            if contracts_val is not None else '—'
        )
        out_html = (
            number_markup(out, rupiah(out), prefix='Rp', places=2, muted_decimals=True)
            if out is not None else kpi_rupiah_html(out)
        )
        overdue_html = (
            number_markup(overdue, rupiah(overdue), prefix='Rp', places=2, muted_decimals=True)
            if overdue is not None else kpi_rupiah_html(overdue)
        )
        c_card = ' data-bmt-stage-card data-bmt-visual-key="contracts"'
        o_card = ' data-bmt-stage-card data-bmt-visual-key="outstanding"'
        a_card = ' data-bmt-stage-card data-bmt-visual-key="overdue"'
    else:
        contracts_html = f'{number(totals["contracts"])} {unit}'
        out_html = kpi_rupiah_html(out)
        overdue_html = kpi_rupiah_html(overdue)
        c_card = o_card = a_card = ''
    return (
        f'<div{c_card}><span>Jumlah kontrak</span><strong>{contracts_html}</strong></div>'
        f'<div{o_card}><span>Sisa pokok</span><b title="{escape(rupiah(out), quote=True)}">{out_html}</b></div>'
        f'<div{a_card}><span>Tunggakan pokok</span><b title="{escape(rupiah(overdue), quote=True)}">{overdue_html}</b></div>'
    )
