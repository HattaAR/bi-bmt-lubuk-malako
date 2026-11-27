"""Two views of one published Marketing snapshot."""

from html import escape

import streamlit as st

from src.auth.ui import page_guard
from src.ui.executive.layout import CATEGORIES, FILTER_KEYS, reset_filters
from src.ui.executive.motion import stage_attributes
from src.ui.shared.formatters import number, percent, rupiah
from src.ui.shared.paths import ROOT

QUALITY_KEY = "marketing_quality_selected"
REVIEW_KEY = "marketing_selected"
COUNT = "Jumlah kontrak"
OUTSTANDING = "Sisa pokok"


def reset_marketing():
    reset_filters()
    for key in (QUALITY_KEY, REVIEW_KEY):
        st.session_state[key] = None


def _bar(key, width, color, *, label=""):
    if width is None or width <= 0:
        return ""
    return (
        f'<span data-bmt-stage-bar data-bmt-visual-key="{escape(key, quote=True)}" '
        f'data-bmt-geometry="{width}" style="width:{width}%;background:{color}" '
        f'title="{escape(label, quote=True)}"></span>'
    )


def composition_html(result, metric):
    is_count = metric == COUNT
    sort_field = "contracts" if is_count else "outstanding_principal"
    groups = sorted(result["groups"], key=lambda group: (group[sort_field] is None, -(group[sort_field] or 0)))
    scope = stage_attributes(dict(result, metric=metric), "Portofolio Marketing", "marketing-composition")
    legend = "".join(
        f'<span><i style="background:{color}"></i>{label}</span>'
        for label, color in CATEGORIES.values()
    )
    rows = []
    for group in groups:
        name = escape(group["label"])
        outstanding = group["outstanding_principal"]
        bars = []
        notes = [f'Tunggakan pokok {rupiah(group["overdue_principal"])}.']
        for code, item in group["collectibility"].items():
            label, color = CATEGORIES[code]
            value = item["contracts"] if is_count else item["outstanding_principal"]
            share = item["contract_share_percent"] if is_count else item["outstanding_share_percent"]
            shown = f"{number(value)} kontrak" if is_count else rupiah(value)
            detail = f"{label}: {shown}. Porsi {percent(share)}."
            notes.append(detail)
            bars.append(_bar(f'{group["key"]}:{code}', share, color, label=detail))
        message = ""
        if not is_count:
            if outstanding is None:
                message = "Porsi tidak tersedia karena sebagian sisa pokok tidak valid atau kosong."
            elif outstanding == 0:
                message = "Sisa pokok nol. Porsi nominal tidak dapat dihitung."
        footnote = f'<small class="mk-note">{message}</small>' if message else ""
        detail = escape(" ".join(notes), quote=True)
        rows.append(
            f'<div class="mk-composition-row" data-marketing="{group["key"]}">'
            f'<div class="mk-row-head"><strong>{name}</strong>'
            f'<span>{number(group["contracts"])} kontrak aktif · {rupiah(outstanding)}</span></div>'
            f'<div class="mk-track" role="img" tabindex="0" aria-label="{detail}" title="{detail}">'
            f'{"".join(bars)}</div>{footnote}</div>'
        )
    denominator = "jumlah kontrak aktif" if is_count else "total sisa pokok"
    return (
        f'<section class="mk-panel mk-composition" {scope} data-bmt-stage-enter>'
        '<h2>Komposisi kolektibilitas</h2>'
        f'<p>Setiap batang menunjukkan porsi terhadap {denominator} marketing tersebut.</p>'
        f'<div class="mk-legend">{legend}</div>{"".join(rows)}'
        '<div class="mk-axis" aria-hidden="true"><span>0%</span><span>100%</span></div></section>'
    )


def workload_html(result):
    scope = stage_attributes(result, "Portofolio Marketing", "marketing-review")
    rows = []
    for group in result["groups"]:
        name = escape(group["label"])
        count, total = group["review_contracts"], group["contracts"]
        share = group["review_share_percent"]
        summary = f"{number(count)} dari {number(total)} kontrak perlu ditinjau ({percent(share)})"
        note = ""
        if count is None:
            summary = f"— dari {number(total)} kontrak perlu ditinjau (—)"
            note = (
                f'<small class="mk-note">Sedikitnya {number(group["known_review_contracts"])} kontrak '
                f'memenuhi kriteria. Status {number(group["unknown_review_records"])} kontrak '
                'belum dapat dipastikan karena tunggakan kosong atau tidak valid.</small>'
            )
        bar = _bar(group["key"], share, "var(--mk-teal)")
        rows.append(
            f'<article class="mk-work-row" data-marketing="{group["key"]}">'
            f'<div class="mk-row-head"><strong>{name}</strong><span>{summary}</span></div>'
            f'<div class="mk-track" aria-hidden="true">{bar}</div>{note}</article>'
        )
    return (
        f'<section class="mk-panel mk-workload" {scope} data-bmt-stage-enter>'
        '<h2>Kontrak yang perlu ditinjau</h2>'
        f'{"".join(rows)}<div class="mk-axis" aria-hidden="true">'
        '<span>0%</span><span>100%</span></div></section>'
    )


def open_marketing(result, *, review=True):
    page_guard("executive")
    selected = st.session_state.get(REVIEW_KEY if review else QUALITY_KEY)
    if type(selected) is not int or not any(g["id"] == selected for g in result["groups"]):
        return

    from src.ui.executive.monitoring import reset_monitor

    reset_monitor()
    st.session_state.pop("_simulation_monitor_return", None)
    st.session_state[FILTER_KEYS[0]] = selected
    st.session_state[FILTER_KEYS[1]] = result["filters"]["sector_id"]
    st.session_state["monitor_scope"] = "Perlu Ditinjau" if review else "Semua Pembiayaan"
    st.session_state["monitor_expected_publication"] = result["publication"]["publication_id"]
    st.switch_page(ROOT / "pages/executive/monitoring.py")


def _select_group(groups, label, key):
    by_id = {g["id"]: g for g in groups}
    if key not in st.session_state or st.session_state[key] not in by_id:
        st.session_state[key] = next(iter(by_id))
    selected = st.selectbox(label, list(by_id), key=key, format_func=lambda value: by_id[value]["label"])
    return by_id[st.session_state[key] if selected is None else selected]


def render_marketing(result):
    totals, groups = result["totals"], result["groups"]
    st.html(
        f'<div class="mk-summary"><strong>{number(totals["contracts"])} kontrak aktif</strong>'
        f'<span>Sisa pokok {rupiah(totals["outstanding_principal"])}</span>'
        f'<span>Tunggakan pokok {rupiah(totals["overdue_principal"])}</span></div>'
    )
    quality, review = st.tabs(("Kualitas Portofolio", "Beban Pemantauan"), key="marketing_tabs")
    with quality:
        if not groups:
            st.info("Tidak ada pembiayaan pada filter ini. Ubah pilihan atau reset filter.")
        else:
            metric = st.segmented_control(
                "Ukuran komposisi", (COUNT, OUTSTANDING), default=COUNT,
                required=True, key="marketing_composition_metric",
            )
            st.html(composition_html(result, metric))
            with st.container(key='marketing_quality_drilldown',horizontal=True,vertical_alignment='bottom'):
                group = _select_group(groups, "Marketing untuk diperiksa", QUALITY_KEY)
                st.button("Lihat pembiayaan di Pemantauan", key="marketing_open_quality", type="primary",
                          on_click=open_marketing, args=(result,), kwargs={"review": False},
                          disabled=type(group["id"]) is not int)
    with review:
        if not groups:
            st.info("Tidak ada pembiayaan pada filter ini. Persentase belum dapat dihitung.")
        else:
            st.caption("Perlu Ditinjau: tunggakan pokok positif atau kolektibilitas KL/D/M. Satu hitungan per kontrak.")
            st.html(workload_html(result))
            group = _select_group(groups, "Marketing untuk tindak lanjut", REVIEW_KEY)
            can_open = type(group["id"]) is int
            st.button("Lihat pembiayaan", key="marketing_open_review", type="primary",
                      on_click=open_marketing, args=(result,), disabled=not can_open)
            if not can_open:
                st.caption("Tautan belum tersedia karena kelompok ini tidak mempunyai ID marketing.")
