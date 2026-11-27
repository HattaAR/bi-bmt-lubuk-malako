"""Page headings and report context shared by the two workspaces."""
from html import escape
import re

import streamlit as st

from src.services.maturity import confirmed_position


MONTH_NAMES = ('Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
               'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember')


def calendar_date(value):
    return f'{value.day} {MONTH_NAMES[value.month - 1]} {value.year}'


def report_label(publication):
    name = ((publication or {}).get('report_name') or '').strip()
    if (re.fullmatch(r'[a-fA-F0-9]{32,64}', name)
            or name.startswith(('active-candidate:', 'reference-candidate:'))
            or name.casefold().rstrip(' ?') == 'admin'):
        return ''
    return name


def page_header(title, *, publication=None, show_position=False):
    context = []
    if name := report_label(publication):
        context.append(name)
    if show_position:
        if confirmed_position(publication):
            context.append('Tanggal posisi: ' + calendar_date(publication['position_date']))
        elif publication:
            context.append('Tanggal posisi belum dikonfirmasi')
        else:
            context.append('Belum ada publikasi aktif')
    metadata = ''
    if context:
        metadata = '<div class="bmt-page-context">' + ''.join(
            f'<span>{escape(text)}</span>' for text in context
        ) + '</div>'
    st.html(f'<header class="bmt-page-header"><h1>{escape(title)}</h1>{metadata}</header>')
