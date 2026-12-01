"""Render saved experiment aggregates on the historical page."""

from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

import streamlit as st

from src.ui.executive.chart_svg import svg_image
from src.ui.executive.motion import stage_attributes
from src.ui.shared.formatters import number, percent
from src.ui.shared.paths import ROOT


COVERAGE_ARTIFACT = ROOT / "docs/analysis/lightgbm-ranking-first/results.json"
# From the privacy and integrity closure of the first ranking experiment.
VERIFIED_SHA256 = "104128405c98dcf83b40491b25fb47a016e131fc8b5b6dbec3881d5a3a216972"


@dataclass(frozen=True)
class Scenario:
    selected: int
    late: int
    random_late: Decimal
    outside: int
    tie_min: int
    tie_max: int


@dataclass(frozen=True)
class CoverageEvidence:
    total: int
    late: int
    on_time: int
    scenarios: dict[int, Scenario]
    curve: tuple[tuple[Decimal, Decimal], ...]


def load_coverage(path: Path | None = None) -> CoverageEvidence | None:
    """Only the verified aggregate is eligible for display."""
    try:
        content = (COVERAGE_ARTIFACT if path is None else path).read_bytes()
    except OSError:
        return None
    if sha256(content).hexdigest() != VERIFIED_SHA256:
        return None

    data = json.loads(content, parse_float=Decimal)
    return CoverageEvidence(
        total=data["test_records"],
        late=data["late_total"],
        on_time=data["on_time_total"],
        scenarios={
            item["coverage_percent"]: Scenario(
                item["k"], item["late_selected"], item["random_expected_late"],
                item["late_not_selected"], item["tie"]["late_min"], item["tie"]["late_max"],
            )
            for item in data["results"]
        },
        curve=tuple((point["inspected_fraction"], point["gain_fraction"]) for point in data["curve"]),
    )


def _comparison_html(evidence: CoverageEvidence, coverage: int) -> str:
    row = evidence.scenarios[coverage]
    scope = stage_attributes(
        {"metric": coverage, "filters": {"evidence": VERIFIED_SHA256}},
        "Evaluasi Pembiayaan Selesai",
        "historical-coverage",
    )
    metrics = (
        ("Record yang dipilih", row.selected),
        ("Kasus terlambat tercakup", row.late),
        ("Kasus terlambat di luar pilihan", row.outside),
    )
    cards = "".join(
        f'<div><span>{label}</span><strong>{number(value)}</strong></div>'
        for label, value in metrics
    )

    inspected = Decimal(row.selected) / evidence.total * 100
    captured = Decimal(row.late) / evidence.late * 100
    y = 100 - captured
    curve_points = " ".join(f"{x * 100:.5f},{(1 - gain) * 100:.5f}" for x, gain in evidence.curve)
    grid = "".join(
        f'<path d="M{i} 0V100 M0 {i}H100" vector-effect="non-scaling-stroke"/>'
        for i in range(0, 101, 25)
    )
    drawing = (
        f'<g fill="none" stroke="#dce5e2">{grid}</g>'
        f'<polygon points="0,100 {curve_points} 100,100" fill="#edf6f2"/>'
        '<path id="random" d="M0 100L100 0" fill="none" stroke="#657786" '
        'stroke-dasharray="5 4" stroke-width="1.5" vector-effect="non-scaling-stroke"/>'
        f'<polyline id="score" points="{curve_points}" fill="none" stroke="#0f766e" '
        'stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<path id="active" d="M0 {y:.5f}H{inspected:.5f}V100" fill="none" stroke="#0f766e" '
        'stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>'
    )
    x_ticks = "".join(f'<span>{i}%</span>' for i in range(0, 101, 25))
    y_ticks = "".join(f'<span>{i}%</span>' for i in range(100, -1, -25))
    return f"""
<section class="hi-root hi-coverage-result" data-coverage="{coverage}" {scope} data-bmt-stage-enter>
  <div class="hi-kpis hi-coverage-kpis" data-bmt-stage-card>{cards}</div>
  <figure class="hi-panel hi-coverage-chart" aria-labelledby="hi-coverage-chart-title">
    <figcaption id="hi-coverage-chart-title">Kurva cakupan pemeriksaan</figcaption>
    <p class="hi-capture-guide">Dengan memeriksa {percent(inspected)} record berskor tertinggi, {percent(captured)} kasus terlambat dalam data uji tercakup.</p>
    <div class="hi-capture-legend">
      <span><i class="hi-capture-swatch hi-capture-swatch-score" aria-hidden="true"></i>Cakupan dengan skor</span>
      <span><i class="hi-capture-swatch hi-capture-swatch-random" aria-hidden="true"></i>Acuan acak tanpa skor</span>
    </div>
    <div class="hi-capture-y">Porsi kasus terlambat yang tertangkap (%)</div>
    <div class="hi-capture-grid">
      <div class="hi-capture-ticks-y" aria-hidden="true">{y_ticks}</div>
      <div class="hi-capture-plot">
        {svg_image(drawing, "hi-capture-svg", stretch=True)}
        <div class="hi-capture-active" style="left:{inspected:.5f}%;top:{y:.5f}%">
          <i aria-hidden="true"></i><span><strong>{percent(captured)} tertangkap</strong><small>{percent(inspected)} diperiksa</small></span>
        </div>
      </div>
      <div class="hi-capture-ticks-x" aria-hidden="true">{x_ticks}</div>
      <div class="hi-capture-x">Porsi kontrak yang diperiksa (%)</div>
    </div>
    <p class="hi-capture-comparison">Pada {number(row.selected)} record terpilih, skor mencakup <strong>{number(row.late)} kasus terlambat</strong> dan acuan acak diperkirakan mencakup <strong>{number(row.random_late, 2)} kasus</strong>.</p>
  </figure>
</section>
"""


def render_coverage() -> None:
    with st.container(key="historical_coverage"):
        st.html('<h2 class="hi-section-title">Simulasi Cakupan Pemeriksaan</h2>')
        evidence = load_coverage()
        if evidence is None:
            st.info("Simulasi belum tersedia. Berkas hasil agregat terverifikasi tidak dapat dibaca atau tidak cocok.")
            return

        st.caption(
            f"Data uji historis: {number(evidence.total)} record pembiayaan selesai. "
            "Tidak memprediksi kontrak aktif."
        )
        st.html('<p class="hi-coverage-label">Cakupan pemeriksaan</p>')
        coverage = st.segmented_control(
            "Cakupan pemeriksaan", tuple(evidence.scenarios), default=10,
            required=True, label_visibility="collapsed",
            format_func=lambda value: f"{value}%", key="historical_coverage_percent",
        )
        st.html(_comparison_html(evidence, coverage))

        row = evidence.scenarios[coverage]
        with st.expander("Cara membaca hasil"):
            st.write(
                f"**{number(row.late)} dari {number(row.selected)} record terpilih** menunjukkan "
                f"berapa pilihan yang benar-benar terlambat. **{number(row.late)} dari "
                f"{number(evidence.late)} seluruh kasus terlambat** menunjukkan berapa kasus "
                "terlambat dalam data uji yang tercakup. Filter laporan tidak mengubah data uji. "
                "Pilihan awal 10% adalah contoh."
            )
            ties = [
                f"{percent}%: {scenario.tie_min}"
                + (f"–{scenario.tie_max}" if scenario.tie_max != scenario.tie_min else "")
                + " kasus"
                for percent, scenario in evidence.scenarios.items()
            ]
            st.write(
                "Skor yang sama di batas pemilihan dapat memengaruhi hasil. "
                f"Jumlah terlambat yang dapat tercakup adalah {', '.join(ties)}. "
                "Rentang tersebut bukan interval kepercayaan."
            )
