"""Scoped presentation tokens; reuse the existing public-asset cache only."""
from html import escape

from src.ui.shared.assets import asset_text,asset_uri
from src.ui.shared.paths import ASSETS


def font_face_css():
    font=asset_uri(ASSETS/'fonts/Inter-latin.woff2','font/woff2')
    return '@font-face{font-family:BmtExecutiveInter;src:url('+font+') format("woff2");font-weight:100 900;font-display:swap;}'


def workspace_css():
    return asset_text(ASSETS/'css/workspace.css')


def scrollable_table(markup, *, css_class, label):
    """Wrap rendered table markup in a named region and a responsive scroll cue."""
    return (
        '<div class="bmt-table-frame">'
        '<p class="bmt-table-hint">Geser tabel ke samping untuk melihat kolom lain.</p>'
        f'<div class="{escape(css_class)}" tabindex="0" role="region" aria-label="{escape(label)}">'
        f'{markup}</div></div>'
    )
