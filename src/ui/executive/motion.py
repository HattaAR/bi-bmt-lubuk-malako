"""Presentation-only metadata and a small shared browser animation controller."""
from decimal import Decimal
import hashlib
from html import escape
import json
from pathlib import Path
import streamlit as st
from src.ui.shared.assets import asset_text

from src.ui.shared.paths import ASSETS


def number_markup(value,final,*,scale=Decimal(1),prefix='',suffix='',places=2,tag='span',muted_decimals=False):
    """Browser presentation only; final Decimal-formatted text is authoritative."""
    if value is None:return escape(final)
    if tag not in ('span','data'):raise ValueError('Unsupported presentation element')
    if muted_decimals and ',' in final:
        whole, frac = final.rsplit(',', 1)
        visual_html = f'{escape(whole)}<span class="bmt-kpi-dec">,{escape(frac)}</span>'
        dec_attr = ' data-bmt-dec-muted="1"'
    else:
        visual_html = escape(final)
        dec_attr = ''
    return (f'<{tag} data-bmt-count="{escape(str(Decimal(value)/scale))}" '
            f'data-bmt-final="{escape(final,quote=True)}" data-bmt-places="{places}" '
            f'data-bmt-prefix="{escape(prefix,quote=True)}" data-bmt-suffix="{escape(suffix,quote=True)}"{dec_attr}>'
            f'<span class="bmt-motion-sr">{escape(final)}</span>'
            f'<{tag} aria-hidden="true">{visual_html}</{tag}></{tag}>')


def compact_rupiah_markup(value,final,*,include_thousands=False,tag='span'):
    """Count-up markup matching compact_rupiah scale and decimal precision."""
    if value is None:return escape(final)
    amount=Decimal(value)
    thresholds=((Decimal('1e12'),' triliun'),(Decimal('1e9'),' miliar'),(Decimal('1e6'),' juta'))
    if include_thousands:
        thresholds=(*thresholds,(Decimal('1e3'),' ribu'))
    for divisor,label in thresholds:
        if abs(amount)>=divisor:
            places=0 if label==' ribu' else (0 if ',' not in final else 2)
            return number_markup(amount,final,scale=divisor,prefix='Rp',suffix=label,places=places,tag=tag)
    places=0 if ',' not in final else 2
    return number_markup(amount,final,prefix='Rp',places=places,tag=tag)


def percent_markup(value,final):
    if value is None:return escape(final)
    return (f'<span data-bmt-count="{escape(str(value),quote=True)}" '
            f'data-bmt-final="{escape(final,quote=True)}">'
            f'<span class="bmt-motion-sr">{escape(final)}</span>'
            f'<span aria-hidden="true">{escape(final)}</span></span>')


def motion_scope(result):
    publication=result.get('publication') or result.get('current') or {}
    identity={key:publication.get(key) for key in
              ('publication_id','dataset_version_id','reference_dataset_version_id')}
    source={'publication':identity,'filters':result.get('filters',{}),
            'metric':result.get('metric'),'group_by':result.get('group_by')}
    return hashlib.sha256(json.dumps(source,sort_keys=True,default=str).encode()).hexdigest()[:24]


def scope_attributes(result,page):
    from src.ui.executive.page_runtime import current_route
    route=current_route()
    route_attribute='' if route is None else f' data-bmt-route="{escape(route,quote=True)}"'
    return f'data-bmt-snapshot="{motion_scope(result)}" data-bmt-page="{escape(page,quote=True)}"'+route_attribute


def stage_attributes(result,page,identity,*,mode='stage'):
    """Opt-in presentation identity; no data/session mutation or extra controller."""
    context=motion_scope(dict(result,metric=None,group_by=None))
    return (scope_attributes(result,page)+' data-bmt-stage data-bmt-root-id="'+escape(identity,quote=True)+
            '" data-bmt-motion="'+escape(mode,quote=True)+'" data-bmt-context="'+context+'"')


def _javascript():
    script=asset_text(ASSETS/'js/motion.js')
    version=hashlib.sha256(script.encode()).hexdigest()[:12]
    return script.replace('__BMT_MOTION_VERSION__',version)


_RUNTIME=st.components.v2.component('bmt_motion_runtime',html='<span data-bmt-runtime hidden></span>',
                                   js=_javascript(),isolate_styles=False)


def load_motion(page,route=None):
    st.html('<style>'+asset_text(ASSETS/'css/motion.css')+'</style>')
    _RUNTIME(data={'page':page,'route':route},key='bmt_motion_runtime')


def present_monitor_detail(identity):
    """One render signal to the existing runtime, never a second controller."""
    signature=motion_scope(dict(filters=dict(identity=identity)))
    _RUNTIME(data={'present':'monitor','signature':signature},key='bmt_monitor_motion_signal')
