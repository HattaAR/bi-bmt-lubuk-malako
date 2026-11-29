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
        context.append(f'<span>{escape(name)}</span>')
    if show_position:
        confirmed = confirmed_position(publication)
        if confirmed:
            position = 'Tanggal posisi: ' + calendar_date(publication['position_date'])
        elif publication:
            position = 'Tanggal posisi belum dikonfirmasi'
        else:
            position = 'Belum ada publikasi aktif'
        context.append(f'<span class="bmt-position-pill" data-confirmed="{str(confirmed).lower()}">{escape(position)}</span>')
    metadata = ''
    if context:
        metadata = '<div class="bmt-page-context">' + ''.join(context) + '</div>'
    st.html(f'<header class="bmt-page-header"><h1>{escape(title)}</h1>{metadata}</header>')
