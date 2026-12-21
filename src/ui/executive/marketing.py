"""Two views of one published Marketing snapshot."""

from decimal import Decimal
from html import escape

import streamlit as st

from src.auth.ui import page_guard
from src.ui.executive.chart_svg import ring_image
from src.ui.executive.layout import CATEGORIES, MARKETING_FILTERS, MONITOR_FILTERS, portfolio_metrics_html, reset_filters
from src.ui.executive.marketing_workload import ordered_workload_groups, workload_html
from src.ui.executive.motion import percent_markup, stage_attributes
from src.ui.shared.formatters import compact_rupiah, number, percent, rupiah
from src.ui.shared.paths import ROOT

REVIEW_KEY = "marketing_selected"


def reset_marketing():
    reset_filters(MARKETING_FILTERS)
    st.session_state[REVIEW_KEY] = None


def ordered_groups(result):
    return sorted(result["groups"], key=lambda group: (
        group["outstanding_principal"] is None,
        -(group["outstanding_principal"] or 0),
        -group["contracts"],
    ))


def quality_summary_html(result):
    scope = stage_attributes(result, "Portofolio Marketing", "marketing-composition")
    return (f'<div class="mk-quality-guide" {scope} data-bmt-stage-enter>'
            '<p>Cincin menunjukkan NPF berbasis sisa pokok. Tiap kartu juga menampilkan porsi '
            'kontrak KL/D/M pada filter aktif.</p></div>')


def quality_card_html(group, *, result=None):
    categories = group["collectibility"]
    balance = group["outstanding_principal"]
    lancar = categories["L"]["outstanding_share_percent"]
    grouped = [categories[code]["outstanding_share_percent"] for code in ("KL", "D", "M")]
    npf_share = sum(grouped) if all(share is not None for share in grouped) else None
    unknown = categories["UNKNOWN"]["contracts"] > 0
    unknown_share = categories["UNKNOWN"]["outstanding_share_percent"]
    series = [
        ("L", "Lancar", CATEGORIES["L"][1], lancar),
        ("KLD", "KL/D/M", "#b45309", npf_share),
    ]
    if unknown:
        series.append(("UNKNOWN", "Tidak dikenali", CATEGORIES["UNKNOWN"][1], unknown_share))
    shape = ring_image([(code, color, share) for code, _, color, share in series], "mk-ring-svg")
    distribution = "".join(
        f'<div><span><i style="background:{color}" aria-hidden="true"></i>{label}</span><b>{percent(share)}</b></div>'
        for _, label, color, share in series
    )
    center = None if unknown else npf_share
    note = ""
    if balance is None:
        note = "Porsi belum tersedia karena sisa pokok tidak valid atau kosong."
    elif balance == 0:
        note = "Sisa pokok nol. Porsi nominal belum tersedia."
    elif unknown:
        note = "NPF belum tersedia karena ada kolektibilitas tidak dikenali."
    details = []
    for code, values in categories.items():
        if code == "UNKNOWN" and not values["contracts"]:
            continue
        category = CATEGORIES[code][0]
        details.append(
            f'<li>{category}: {number(values["contracts"])} kontrak '
            f'({percent(values["contract_share_percent"])}) · {rupiah(values["outstanding_principal"])} '
            f'({percent(values["outstanding_share_percent"])} sisa pokok).</li>'
        )
    name = escape(group["label"])
    contracts, npf_contracts = group["contracts"], group["npf_contracts"]
    contract_share = Decimal(npf_contracts) * 100 / contracts if contracts else None
    amount_rows = (
        ("Sisa pokok", compact_rupiah(balance, include_thousands=True), rupiah(balance)),
        ("Tunggakan pokok", compact_rupiah(group["overdue_principal"], include_thousands=True), rupiah(group["overdue_principal"])),
    )
    totals = "".join(f'<div><dt>{title}</dt><dd title="{exact}">{shown}</dd></div>'
                     for title, shown, exact in amount_rows)
    hint = f'<small class="mk-note">{note}</small>' if note else ""
    card_scope = (
        f' {stage_attributes(result, "Portofolio Marketing", "marketing-card-" + group["key"])} '
        f'data-bmt-stage-card data-bmt-visual-key="{escape(group["key"], quote=True)}"'
        if result is not None else ""
    )
    donut_attr = " data-bmt-quality-donut" if (result is not None and center is not None and balance) else ""
    center_html = (
        percent_markup(center, percent(center)) if (result is not None and center is not None)
        else (percent(center) if center is not None else "T/A")
    )
    return (
        f'<article class="mk-quality-card" data-marketing="{escape(group["key"], quote=True)}"{card_scope}><h3>{name}</h3>'
        f'<div class="mk-card-overview"><div class="mk-ring"{donut_attr}>{shape}<div class="mk-ring-label">'
        f'<strong>{center_html}</strong><span>NPF (KL/D/M)</span></div></div>'
        f'<div class="mk-ring-shares">{distribution}</div></div>{hint}'
        f'<dl class="mk-card-totals"><div><dt>Kontrak aktif</dt><dd>{number(contracts)}</dd></div>'
        f'<div><dt>Kontrak KL/D/M</dt><dd>{number(npf_contracts)} kontrak ({percent(contract_share)})</dd></div>'
        f'{totals}</dl>'
        f'<details><summary>Rincian kolektibilitas</summary><ul>{"".join(details)}</ul></details></article>'
    )


def open_marketing(result, *, review=True, selected=None):
    page_guard("executive")
    if review:
        selected = st.session_state.get(REVIEW_KEY)
    if type(selected) is not int or not any(g["id"] == selected for g in result["groups"]):
        return

    from src.ui.executive.monitoring import mark_monitor_drilldown, reset_monitor

    reset_monitor()
    st.session_state[MONITOR_FILTERS[0]] = selected
    st.session_state[MONITOR_FILTERS[1]] = result["filters"]["sector_id"]
    st.session_state["monitor_scope"] = "Perlu Ditinjau" if review else "Semua Pembiayaan"
    st.session_state["monitor_expected_publication"] = result["publication"]["publication_id"]
    mark_monitor_drilldown()
    st.switch_page(ROOT / "pages/executive/monitoring.py")


def _select_group(groups, label, key):
    by_id = {g["id"]: g for g in groups}
    if key not in st.session_state or st.session_state[key] not in by_id:
        st.session_state[key] = next(iter(by_id))
    selected = st.selectbox(label, list(by_id), key=key, format_func=lambda value: by_id[value]["label"])
    return by_id[st.session_state[key] if selected is None else selected]


def render_marketing(result):
    totals, groups = result["totals"], result["groups"]
    kpi_scope = stage_attributes(result, "Portofolio Marketing", "marketing-kpis")
    st.html(f'<div class="mk-summary" {kpi_scope}>{portfolio_metrics_html(totals, active=True, animate=True)}</div>')
    quality, review = st.tabs(("Kualitas Portofolio", "Beban Pemantauan"), key="marketing_tabs")
    with quality:
        if not groups:
            st.info("Tidak ada pembiayaan pada filter ini. Ubah pilihan atau reset filter.")
        else:
            st.html(quality_summary_html(result))
            with st.container(key="marketing_cards", horizontal=True, gap="small", vertical_alignment="top"):
                for group in ordered_groups(result):
                    identifier, key = group["id"], group["key"]
                    with st.container(key=f"marketing_card_{key}", border=True):
                        st.html(quality_card_html(group, result=result))
                        st.button("Lihat pembiayaan", key=f"marketing_open_quality_{key}", width="stretch",
                                  on_click=open_marketing, args=(result,),
                                  kwargs={"review": False, "selected": identifier},
                                  disabled=type(identifier) is not int,
                                  help=f'Buka pembiayaan {group["label"]} di Pemantauan')
    with review:
        if not groups:
            st.info("Tidak ada pembiayaan pada filter ini. Persentase belum dapat dihitung.")
        else:
            st.caption("Perlu Ditinjau: tunggakan pokok positif atau kolektibilitas KL/D/M. Satu hitungan per kontrak.")
            st.html(workload_html(result))
            with st.container(key="marketing_drilldown", border=True, horizontal=True, vertical_alignment="bottom"):
                group = _select_group(ordered_workload_groups(result), "Marketing untuk tindak lanjut", REVIEW_KEY)
                can_open = type(group["id"]) is int
                st.button("Lihat pembiayaan", key="marketing_open_review", type="primary",
                          on_click=open_marketing, args=(result,), disabled=not can_open)
            if not can_open:
                st.caption("Tautan belum tersedia karena kelompok ini tidak mempunyai ID marketing.")
