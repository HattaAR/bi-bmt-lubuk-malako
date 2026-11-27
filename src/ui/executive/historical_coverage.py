"""Render saved experiment aggregates on the historical page."""

from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

import streamlit as st

from src.ui.executive.motion import stage_attributes
from src.ui.shared.formatters import number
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

    upper = row.selected
    bars = []
    for key, label, value, places in (
        ("model", "Pemilihan menurut skor model", row.late, 0),
        ("random", "Ekspektasi pemilihan acak", row.random_late, 2),
    ):
        width = Decimal(value) * 100 / upper
        bars.append(
            f'<div class="hi-coverage-row">'
            f'<div class="hi-coverage-label"><span>{label}</span><strong>{number(value, places)} kasus</strong></div>'
            f'<div class="hi-coverage-track" aria-hidden="true">'
            f'<i class="hi-coverage-bar hi-coverage-{key}" data-bmt-stage-bar '
            f'data-bmt-visual-key="{key}" data-bmt-geometry="{value}|{width}" style="width:{width}%"></i>'
            f'</div></div>'
        )
    return f"""
<section class="hi-root hi-coverage-result" data-coverage="{coverage}" {scope} data-bmt-stage-enter>
  <div class="hi-kpis hi-coverage-kpis" data-bmt-stage-card>{cards}</div>
  <figure class="hi-panel hi-coverage-chart" aria-labelledby="hi-coverage-chart-title">
    <figcaption id="hi-coverage-chart-title">Kasus terlambat pada kapasitas yang sama</figcaption>
    {''.join(bars)}
    <div class="hi-coverage-axis" aria-hidden="true"><span>0 kasus</span><span>{number(upper)} kasus</span></div>
  </figure>
</section>
"""


def render_coverage() -> None:
    with st.container(key="historical_coverage"):
        st.subheader("Simulasi Cakupan Pemeriksaan")
        evidence = load_coverage()
        if evidence is None:
            st.info("Simulasi belum tersedia. Berkas hasil agregat terverifikasi tidak dapat dibaca atau tidak cocok.")
            return

        st.caption(
            f"Data uji historis: {number(evidence.total)} record pembiayaan selesai. "
            "Tidak memprediksi kontrak aktif."
        )
        coverage = st.segmented_control(
            "Cakupan pemeriksaan", tuple(evidence.scenarios), default=10,
            required=True, format_func=lambda value: f"{value}%", key="historical_coverage_percent",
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
