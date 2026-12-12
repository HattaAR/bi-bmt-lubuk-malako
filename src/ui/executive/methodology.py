"""Compact leader-facing dashboard guide, K-Means segmentation overview, and KPI definitions."""
from html import escape
import streamlit as st
from src.services.methodology import ANALYSES, filter_definitions, public_documentation, segmentation_metadata
from src.auth.ui import protected_action
from src.auth.actions import read_history_trends
from src.ui.shared.assets import asset_text
from src.ui.shared.design import scrollable_table
from src.ui.shared.paths import ROOT
from src.ui.executive.layout import modern_shell_css
from src.ui.executive.history_trends import export_text
from src.ui.shared.header import page_header
from src.ui.executive.motion import scope_attributes

TABS = (':material/menu_book: Panduan & Segmentasi', ':material/dataset: Data & Definisi')


def table(headers, rows, *, label, cls=''):
    body = ''.join('<tr>' + ''.join('<td>' + value + '</td>' for value in row) + '</tr>' for row in rows)
    heading = ''.join('<th scope="col">' + escape(h) + '</th>' for h in headers)
    markup = '<table><thead><tr>' + heading + '</tr></thead><tbody>' + body + '</tbody></table>'
    return scrollable_table(markup, css_class=f'mm-table-scroll {cls}'.strip(), label=label)


def usage_html():
    rows = [[escape(value) for value in row] for row in ANALYSES]
    return (
        '<h2>Panduan membaca dashboard</h2>'
        + table(('Analisis', 'Informasi yang Dibaca', 'Batas Penggunaan'), rows, label='Fungsi setiap analisis', cls='mm-guide-table')
        + '<ol class="mm-steps">'
        + '<li><b>1</b><span>Pastikan sumber dan cakupan filter</span></li>'
        + '<li><b>2</b><span>Tinjau nominal serta kolektibilitas</span></li>'
        + '<li><b>3</b><span>Konfirmasikan kondisi sebelum tindak lanjut</span></li>'
        + '</ol>'
    )


def segmentation_html(meta=None):
    info = segmentation_metadata() if meta is None else meta
    return (
        f'<div class="mm-status-row"><div><h2>{escape(info["title"])}</h2>'
        f'<p class="mm-muted">{escape(info["summary"])}</p></div>'
        f'<span class="mm-status">{escape(info["badge"])}</span></div>'
        f'<p class="mm-limit">{escape(info["limit"])}</p>'
    )


def segmentation_details_html(meta=None):
    info = segmentation_metadata() if meta is None else meta
    rows = [[escape(label), escape(detail)] for label, detail in info['details']]
    return table(('Aspek', 'Penjelasan'), rows, label='Detail segmentasi K-Means')


def definitions_html(rows):
    return table(
        ('Indikator', 'Pengertian / Perhitungan', 'Cakupan dan Batas'),
        [[escape(v) for v in row] for row in rows],
        label='Definisi indikator',
        cls='mm-definition-table',
    )


def section_html(context, section, html, *, detail=False):
    attributes = scope_attributes(dict(context, metric=section), 'Panduan Membaca Dashboard') + ' data-bmt-motion="methodology"'
    marker = 'data-bmt-methodology-detail' if detail else 'data-bmt-methodology-enter'
    return '<section class="mm-section mm-' + section + '" ' + attributes + ' ' + marker + '>' + html + '</section>'


def render():
    with st.container(key='executive_home'), st.container(key='executive_methodology_page'), st.container(key='methodology_redesign'):
        st.html('<style>' + modern_shell_css() + asset_text(ROOT / 'assets/css/methodology.css') + '</style>')
        context = protected_action(read_history_trends)
        current = context['current']
        report = next((r for r in context['reports'] if current and r['publication_id'] == current['publication_id']), None)
        with st.container(key='methodology_header'):
            title, download = st.columns([4, 1], vertical_alignment='center')
            with title:
                page_header('Panduan Membaca Dashboard', publication=report, show_position=True)
            with download:
                st.download_button(
                    'Unduh Panduan',
                    public_documentation(),
                    file_name='panduan-dashboard.md',
                    mime='text/markdown',
                    icon=':material/description:',
                )
        st.html(
            '<div class="mm-summary"><span>Dasar pembacaan: <strong>publikasi dan filter yang sama</strong></span>'
            '<span>Ekspor: <strong>' + escape(export_text(report) if report else 'Belum tercatat') + '</strong></span></div>'
        )
        if st.session_state.get('methodology_tabs', TABS[0]) not in TABS:
            st.session_state['methodology_tabs'] = TABS[0]
        guide_tab, data_tab = st.tabs(TABS, key='methodology_tabs', on_change='rerun')
        if guide_tab.open:
            meta = segmentation_metadata()
            with guide_tab, st.container(key='methodology_usage_content'):
                with st.container(key='methodology_usage', border=True):
                    st.html(section_html(context, 'guide', usage_html()))
                with st.container(key='methodology_links', horizontal=True):
                    for path, label in (
                        ('home', 'Ringkasan Portofolio'),
                        ('monitoring', 'Pemantauan Pembiayaan'),
                        ('historical', 'Evaluasi Pembiayaan Selesai'),
                    ):
                        st.page_link(ROOT / f'pages/executive/{path}.py', label=label, icon=':material/arrow_forward:')
                with st.container(key='methodology_status', border=True):
                    st.html(segmentation_html(meta))
                    with st.expander('Metode, fitur, dan batas penggunaan', key='methodology_segmentation_details', on_change='rerun') as details:
                        if details.open:
                            st.html(section_html(context, 'features', segmentation_details_html(meta), detail=True))
        if data_tab.open:
            with data_tab, st.container(key='methodology_data_content'):
                with st.container(key='methodology_definitions', border=True):
                    heading, search = st.columns([3, 1], vertical_alignment='center')
                    with heading:
                        st.html(section_html(context, 'definitions', '<h2>Arti Indikator Dashboard</h2>'))
                    with search:
                        query = st.text_input(
                            'Cari indikator',
                            key='methodology_indicator_search',
                            label_visibility='collapsed',
                            placeholder='Cari indikator…',
                            max_chars=100,
                            icon=':material/search:',
                        )
                    definitions = filter_definitions(query)
                    if definitions:
                        st.html(definitions_html(definitions))
                    else:
                        st.info('Tidak ada indikator yang cocok dengan pencarian.')
