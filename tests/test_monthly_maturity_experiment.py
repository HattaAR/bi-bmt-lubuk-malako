from datetime import date
import json
from types import SimpleNamespace
from unittest import FunctionTestCase

import numpy as np
import pandas as pd

from scripts.evaluate_monthly_maturity import (
    collect_cohorts,
    last_day,
    meets_minimum,
    observed_calendar,
    outcomes_at,
    split_month,
    summarize,
)
from src.services.model_features import DTYPES, FEATURES


def test_cohort_includes_realization_on_cutoff_and_excludes_closure_on_cutoff():
    def source_record(realized, due, closed):
        return {
            "eligible": True, "realization_date": realized, "original_maturity_date": due,
            "completion_date": closed,
            "raw_values": {
                "bi_jangka_waktu": {"value": 1},
                "jml_pinjaman": {"value": 1000},
                "bi_suku_bunga": {"value": 12.5},
            },
        }

    cutoff, due = date(2024, 2, 29), date(2024, 3, 15)
    same_values = source_record(cutoff, due, due)
    candidate = SimpleNamespace(rows=[
        same_values,
        source_record(date(2024, 1, 31), due, cutoff),
        source_record(date(2024, 3, 1), due, due),
        same_values,
    ])
    records, exclusions = collect_cohorts(candidate)
    assert len(records) == 2
    assert exclusions == {"closed_by_own_cutoff": 1, "not_realized_by_own_cutoff": 1}
    assert records.loc[:, list(FEATURES)].dtypes.astype(str).to_dict() == DTYPES
    assert records["durasi_kontrak_hari"].tolist() == [15, 15]
    assert "completion_date" not in FEATURES


def test_label_at_cutoff_includes_still_open_matured_and_preserves_unknown():
    cut = date(2025, 5, 31)
    after = date(2025, 6, 1)
    predictions = outcomes_at(pd.DataFrame({
        "original_maturity_date": [cut, cut, after, after],
        "completion_date": [cut, after, after, cut],
    }), cut)
    assert predictions.iloc[[0, 1, 3]].tolist() == [0, 1, 0]
    assert pd.isna(predictions.iloc[2])


def test_time_windows_are_disjoint_and_calibration_has_no_gap():
    months = pd.period_range("2022-12", "2025-07", freq="M")
    frame = pd.DataFrame({"month": months})
    train, cal, test = split_month(frame, pd.Period("2023-02"), pd.Period("2025-06"))
    assert str(train["month"].min()) == "2023-02"
    assert str(train["month"].max()) == "2024-11"
    assert cal["month"].tolist() == list(pd.period_range("2024-12", "2025-05", freq="M"))
    assert test["month"].tolist() == [pd.Period("2025-06")]
    assert last_day(test["month"].iloc[0] - 1) == date(2025, 5, 31)


def test_calendar_uses_only_full_end_month_and_excludes_first_month():
    def candidate(last):
        return SimpleNamespace(rows=[
            {"eligible": True, "completion_date": date(2023, 1, 2)},
            {"eligible": True, "completion_date": last},
        ])

    start, end, *_ = observed_calendar(candidate(date(2026, 7, 31)))
    assert str(start) == "2023-02"
    assert str(end - 3) == "2026-04"
    assert str(end - 6) == "2026-01"
    _, end, *_ = observed_calendar(candidate(date(2026, 7, 30)))
    assert str(end) == "2026-06"


def test_minimum_requires_volume_and_each_class():
    assert meets_minimum(pd.Series([0] * 40 + [1] * 10), 50)
    assert not meets_minimum(pd.Series([0] * 60 + [1] * 9), 50)
    assert not meets_minimum(pd.Series([0] * 39 + [1] * 10), 50)


def test_summary_distinguishes_continuous_auc_from_fixed_threshold_and_exports():
    monthly = pd.DataFrame({
        "maturity_month": ["2025-01", "2025-02"],
        "actual_late": [1, 1],
        "baseline_forecast": [.8, .8], "ml_forecast": [.7, .7],
        "baseline_absolute_error": [.2, .2], "ml_absolute_error": [.3, .3],
    })
    outcomes = [(True, np.array([0, 1]), np.array([.3, .4]))] * 2
    report = json.loads(json.dumps(summarize(monthly, outcomes), allow_nan=False))
    assert report["ml_losses"] == 2
    assert report["classification"]["accuracy"] == .50
    assert report["classification"]["recall"] == 0
    assert report["classification"]["roc_auc"] == 1
    assert report["reaches_0_70"]["roc_auc"] is True
    assert report["reaches_0_70"]["accuracy"] is False


def load_tests(loader, suite, pattern):
    # The project's audit environment has unittest and no pytest dependency.
    for name, test in globals().items():
        if name.startswith("test_"):
            suite.addTest(FunctionTestCase(test))
    return suite
