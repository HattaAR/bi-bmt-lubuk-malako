"""Plot Marketing workload from published counts and amounts."""
from decimal import Decimal
from html import escape
from math import ceil, sqrt

from src.ui.executive.chart_svg import svg_image
from src.ui.executive.motion import stage_attributes
from src.ui.shared.formatters import compact_rupiah, number, percent, rupiah


def _finding(groups):
    findings = []
    for field, label, format_value in (
        ("review_contracts", "Kasus terbanyak", lambda value: f"{number(value)} kasus"),
        ("overdue_principal", "Tunggakan terbesar", compact_rupiah),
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


def _detail(group):
    count, total = group["review_contracts"], group["contracts"]
    if count is None:
        review = (f'Sedikitnya {number(group["known_review_contracts"])} kontrak memenuhi kriteria. '
                  f'Status {number(group["unknown_review_records"])} belum dapat dipastikan.')
    else:
        review = f'{number(count)} dari {number(total)} kontrak perlu ditinjau ({percent(group["review_share_percent"])}).'
    return (f'{group["label"]}. {review} Tunggakan pokok {rupiah(group["overdue_principal"])}. '
            f'Sisa pokok {rupiah(group["outstanding_principal"])}.')


def _bubble(group, x, y, largest_balance):
    balance = group["outstanding_principal"]
    radius = max(5.0, 17 * sqrt(balance / largest_balance)) if balance and largest_balance else 4.0
    fill = "#9ccdc4" if balance else "white"
    dash = ' stroke-dasharray="10 8"' if balance is None else ''
    bubble = svg_image(
        f'<circle cx="50" cy="50" r="43" fill="{fill}" stroke="#0f766e" stroke-width="8"{dash}/>',
        "mk-bubble-svg",
    )
    return (f'<span class="mk-bubble" data-marketing="{escape(group["key"], quote=True)}" '
            f'data-cases="{group["review_contracts"]}" data-arrears="{group["overdue_principal"]}" '
            f'title="{escape(_detail(group), quote=True)}" '
            f'style="left:{x:.5f}%;top:{y:.5f}%;--diameter:{2 * radius:.3f}px">{bubble}</span>')


def _quadrant(groups):
    by_height = sorted(groups, key=lambda g: (-g["overdue_principal"], -g["review_contracts"]))
    max_cases = max(g["review_contracts"] for g in groups)
    max_arrears = max(g["overdue_principal"] for g in groups)
    largest_balance = max((g["outstanding_principal"] or 0 for g in groups))
    cases_domain, arrears_domain = max_cases or 1, max_arrears or Decimal(1)
    mean_x = Decimal(sum(g["review_contracts"] for g in groups)) / len(groups) / cases_domain * 100
    mean_y = 100 - sum(g["overdue_principal"] for g in groups) / len(groups) / arrears_domain * 100
    # Labels use a shared side rail. Align each leader with the middle of its
    # reserved row so coincident or nearly coincident bubbles still read clearly.
    heights = [max(58, 16 * (ceil(len(g["label"]) / 12) + 2) + 8) for g in by_height]
    height = max(244, sum(heights))
    cell_extra = (height - sum(heights)) / len(groups)
    top, connectors, labels, bubbles = 0, [], [], []
    for group, size in zip(by_height, heights):
        x = Decimal(group["review_contracts"]) / cases_domain * 100
        y = 100 - group["overdue_principal"] / arrears_domain * 100
        lane_height = size + cell_extra
        label_y = (top + lane_height / 2) / height * 100
        top += lane_height
        connectors.append(
            f'<path d="M{x:.5f} {y:.5f}L100 {label_y:.5f}" vector-effect="non-scaling-stroke"/>'
        )
        bubbles.append((group["outstanding_principal"] or 0, _bubble(group, x, y, largest_balance)))
        labels.append(
            f'<div class="mk-bubble-label" tabindex="0" '
            f'title="{escape(_detail(group), quote=True)}" aria-label="{escape(_detail(group), quote=True)}" '
            f'style="top:{label_y:.5f}%"><strong>{escape(group["label"])}</strong>'
            f'<small>{number(group["review_contracts"])} kasus · {compact_rupiah(group["overdue_principal"], include_thousands=True)}</small></div>'
        )
    grid = "".join(f'<path d="M0 {line}H100" vector-effect="non-scaling-stroke"/>' for line in (0, 25, 50, 75, 100))
    area = f'<rect x="{mean_x:.5f}" y="0" width="{100 - mean_x:.5f}" height="{mean_y:.5f}" fill="#fffbeb"/>'
    drawing = (
        area + f'<g fill="none" stroke="#e0e8e4">{grid}</g>'
        f'<g fill="none" stroke="#b0c4be">{"".join(connectors)}</g>'
        '<path d="M0 0V100H100" fill="none" stroke="#8b9e97" vector-effect="non-scaling-stroke"/>'
        f'<path id="average" d="M{mean_x:.5f} 0V100 M0 {mean_y:.5f}H100" fill="none" '
        'stroke="#778b83" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>'
    )
    priority = '<span>Prioritas pantau: kasus &amp; tunggakan tinggi</span>' if max_cases and max_arrears else ''
    sorted_bubbles = "".join(bubble for _, bubble in sorted(bubbles, key=lambda pair: pair[0], reverse=True))
    return f"""
      <figure class="mk-quadrant" aria-label="Kuadran beban pemantauan">
        <div class="mk-plot-heading"><strong>Tunggakan pokok (Rp)</strong>{priority}</div>
        <div class="mk-plot-grid" style="--mk-plot-height:{height:.1f}px">
          <div class="mk-ticks-y" aria-hidden="true"><span>{compact_rupiah(arrears_domain, include_thousands=True)}</span><span>Rp0</span></div>
          <div class="mk-plane">{svg_image(drawing, "mk-quadrant-svg", stretch=True)}{sorted_bubbles}</div>
          <div class="mk-plot-labels">{"".join(labels)}</div>
          <div class="mk-ticks-x" aria-hidden="true"><span>0</span><span>{number(cases_domain)}</span></div>
          <strong class="mk-axis-x">Jumlah kontrak perlu ditinjau (kasus)</strong>
        </div>
        <figcaption>Ukuran gelembung mengikuti sisa pokok. Garis putus-putus menandai rata-rata petugas pada grafik.</figcaption>
      </figure>"""


def workload_html(result):
    scope = stage_attributes(result, "Portofolio Marketing", "marketing-review")
    groups = result["groups"]
    plotted = [g for g in groups if g["review_contracts"] is not None and g["overdue_principal"] is not None]
    excluded = [g for g in groups if g not in plotted]
    chart = _quadrant(plotted) if plotted else ""
    finding = _finding(groups) if groups else "Tidak ada marketing pada filter aktif."
    notes = "".join(f'<li>{escape(_detail(g))}</li>' for g in excluded)
    if notes:
        notes = f'<div class="mk-unplotted"><strong>Data belum lengkap untuk diplot</strong><ul>{notes}</ul></div>'
    return (
        f'<section class="mk-panel mk-workload" aria-labelledby="mk-workload-title" {scope} data-bmt-stage-enter>'
        '<h2 id="mk-workload-title">Kasus perlu ditinjau dan tunggakan per marketing</h2>'
        f'<p class="mk-finding">{escape(finding)}</p>{chart}{notes}</section>'
    )
