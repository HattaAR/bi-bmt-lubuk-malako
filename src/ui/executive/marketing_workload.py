"""Render mirrored Marketing workload bars from published counts and amounts."""
from decimal import Decimal
from html import escape

from src.ui.executive.motion import stage_attributes
from src.ui.shared.formatters import compact_rupiah, number, percent, rupiah


def _amount(value):
    if value is None:
        return "—"
    if value == 0:
        return "Rp0"
    return compact_rupiah(value, include_thousands=True)


def _finding(groups):
    findings = []
    for field, label, format_value in (
        ("review_contracts", "Kasus terbanyak", lambda value: f"{number(value)} kasus"),
        ("overdue_principal", "Tunggakan terbesar", _amount),
    ):
        known = [group for group in groups if group[field] is not None]
        if known:
            leader = max(known, key=lambda group: group[field])
            if leader[field] > 0:
                findings.append(f"{label} pada {leader['label']} ({format_value(leader[field])})")
            elif len(known) == len(groups):
                findings.append("Tidak ada kasus perlu ditinjau" if field == "review_contracts" else "Tidak ada tunggakan pokok")
    if len(findings) < 2 or any(
        group["review_contracts"] is None or group["overdue_principal"] is None for group in groups
    ):
        return " · ".join(findings + ["Sebagian data beban belum lengkap."])
    return " · ".join(findings) + "."


def _review_detail(group):
    count = group["review_contracts"]
    if count is None:
        return (f'Sedikitnya {number(group["known_review_contracts"])} kontrak memenuhi kriteria. '
                f'Status {number(group["unknown_review_records"])} belum dapat dipastikan.')
    return (f'{number(count)} dari {number(group["contracts"])} kontrak perlu ditinjau '
            f'({percent(group["review_share_percent"])}).')


def _metric_cell(kind, value, maximum, label, detail, *, key=""):
    fill = ""
    if value is None:
        width_attribute = ""
    else:
        width = Decimal(value) * 100 / maximum if maximum else 0
        width_attribute = f' style="width:{width:.5f}%"'
        if value > 0:
            bar_attr = "data-bmt-stage-bar-rtl" if kind == "cases" else "data-bmt-stage-bar"
            bar_motion = (
                f' {bar_attr} data-bmt-visual-key="{escape(key, quote=True)}:{kind}" '
                f'data-bmt-geometry="{value}|{width:.4f}"'
            )
        else:
            bar_motion = ""
        fill = f'<span class="mk-workload-fill"{bar_motion} aria-hidden="true"></span>'
    emphasis = ' mk-workload-max' if maximum > 0 and value == maximum else ''
    tip = escape(detail, quote=True)
    return (f'<td class="mk-workload-{kind}" tabindex="0" title="{tip}" aria-label="{tip}">'
            f'<div class="mk-workload-metric"><span class="mk-workload-bar"{width_attribute}>{fill}'
            f'<span class="mk-workload-value{emphasis}">{label}</span></span></div></td>')


def _scale_cell(kind, maximum, zero, label):
    outer_tick = f'<span class="mk-workload-scale-max">{label}</span>' if maximum > 0 else ''
    return (f'<td class="mk-workload-{kind}"><div class="mk-workload-scale">'
            f'{outer_tick}<span class="mk-workload-scale-zero">{zero}</span></div></td>')


def ordered_workload_groups(result):
    return sorted(result["groups"], key=lambda group: (
        group["review_contracts"] is None,
        -(group["review_contracts"] or 0),
        group["overdue_principal"] is None,
        -(group["overdue_principal"] or 0),
        group["label"].casefold(),
    ))


def workload_html(result):
    scope = stage_attributes(result, "Portofolio Marketing", "marketing-review")
    groups = ordered_workload_groups(result)
    finding = _finding(groups) if groups else "Tidak ada marketing pada filter aktif."
    ranking = ""
    if groups:
        max_cases = max(group["review_contracts"] or 0 for group in groups)
        max_arrears = max(group["overdue_principal"] or 0 for group in groups)
        rows = []
        for group in groups:
            count, arrears = group["review_contracts"], group["overdue_principal"]
            cases_cell = _metric_cell("cases", count, max_cases, number(count), _review_detail(group), key=group["key"])
            arrears_detail = "Tunggakan pokok belum tersedia." if arrears is None else f"Tunggakan pokok {rupiah(arrears)}."
            arrears_cell = _metric_cell("arrears", arrears, max_arrears,
                                        _amount(arrears), arrears_detail, key=group["key"])
            rows.append(f'<tr data-marketing="{escape(group["key"], quote=True)}">'
                        f'{cases_cell}<th scope="row">{escape(group["label"])}</th>{arrears_cell}</tr>')
        cases_scale = _scale_cell("cases", max_cases, "0", number(max_cases))
        arrears_scale = _scale_cell("arrears", max_arrears, "Rp0", _amount(max_arrears))
        ranking = (
            '<table class="mk-workload-ranking" aria-labelledby="mk-workload-title">'
            '<colgroup><col><col class="mk-workload-name-column"><col></colgroup>'
            '<thead><tr><th scope="col" class="mk-workload-cases" aria-sort="descending">'
            '<span class="mk-workload-key">Kontrak perlu ditinjau</span></th>'
            '<th scope="col">Marketing</th>'
            '<th scope="col" class="mk-workload-arrears">'
            '<span class="mk-workload-key">Tunggakan pokok</span></th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody><tfoot aria-hidden="true">'
            f'<tr>{cases_scale}<td></td>{arrears_scale}</tr></tfoot></table>'
        )
    return (
        f'<section class="mk-panel mk-workload" aria-labelledby="mk-workload-title" {scope} data-bmt-stage-enter>'
        '<h2 id="mk-workload-title">Kasus perlu ditinjau dan tunggakan per marketing</h2>'
        f'<p class="mk-finding">{escape(finding)}</p>{ranking}</section>'
    )
