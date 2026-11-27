"""Offline retrospective evaluation. Reads historical Excel and parameter JSON."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, roc_auc_score

from src.etl.historical import DEFAULT_FILE, prepare_historical
from src.services.model_features import DTYPES, FEATURES, FeatureValidationError, transform_record


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "models/lightgbm_6fitur/metadata_model.json"
OUTPUT = ROOT / "docs/analysis/lightgbm-monthly-maturity/monthly.csv"
DATES = ("realization_date", "original_maturity_date", "completion_date")
NUMERIC_FIELDS = ("bi_jangka_waktu", "jml_pinjaman", "bi_suku_bunga")
CALIBRATION_MONTHS = 6
MIN_TRAIN_MONTHS = 6
TIE_TOLERANCE = 1e-9


def last_day(month):
    return month.end_time.date()


def in_cohort(realization, completion, cutoff):
    return realization <= cutoff < completion


def outcomes_at(records, cutoff):
    """Return as-of labels, with NA only when neither maturity nor closure is known."""
    maturity = records["original_maturity_date"]
    completion = records["completion_date"]
    closed = completion <= cutoff
    due = maturity <= cutoff
    # A still-open record is late once its due date ends, irrespective of its
    # eventual completion date. Closed records already have a known label.
    late = (closed & (completion > maturity)) | (~closed & due)
    return late.astype("Int64").where(closed | due)


def collect_cohorts(candidate):
    exclusions = Counter()
    rows = []
    for row in candidate.rows:
        if not row["eligible"]:
            exclusions["invalid_dates"] += 1
            continue
        realization, maturity, completion = (row[name] for name in DATES)
        month = pd.Period(maturity, freq="M")
        cutoff = last_day(month - 1)
        if not in_cohort(realization, completion, cutoff):
            reason = "closed_by_own_cutoff" if completion <= cutoff else "not_realized_by_own_cutoff"
            exclusions[reason] += 1
            continue
        numeric = {name: row["raw_values"][name]["value"] for name in NUMERIC_FIELDS}
        try:
            features = transform_record(
                dict(numeric, tgl_realisasi=realization, tgl_jatuh_tempo=maturity),
                source_kind="historical",
            )
        except FeatureValidationError as error:
            exclusions[f"invalid_feature:{error}"] += 1
            continue
        rows.append(dict(zip(DATES, (realization, maturity, completion))) | features | {"month": month})
    frame = pd.DataFrame(rows, columns=[*DATES, *FEATURES, "month"]).astype(DTYPES)
    if len(frame) + sum(exclusions.values()) != len(candidate.rows):
        raise RuntimeError("Source reconciliation failed")
    return frame, dict(exclusions)


def observed_calendar(candidate):
    dates = [row["completion_date"] for row in candidate.rows if row["eligible"]]
    first, last = min(dates), max(dates)
    end_month = pd.Period(last, freq="M")
    if last != last_day(end_month):
        end_month -= 1
    return pd.Period(first, freq="M") + 1, end_month, first, last


def split_month(records, start, test_month):
    cal_start = test_month - CALIBRATION_MONTHS
    month = records["month"]
    return (
        records.loc[(month >= start) & (month < cal_start)],
        records.loc[(month >= cal_start) & (month < test_month)],
        records.loc[month == test_month],
    )


def meets_minimum(labels, minimum):
    if labels.isna().any():
        raise RuntimeError("An included historical outcome was still unknown")
    return len(labels) >= minimum and int(labels.sum()) >= 10 and int((labels == 0).sum()) >= 10


def check_june(candidate, records):
    month = pd.Period("2025-06", freq="M")
    cutoff = last_day(month - 1)
    _, cal, test = split_month(records, month - 12, month)
    due = [
        row for row in candidate.rows
        if row["eligible"] and pd.Period(row["original_maturity_date"], freq="M") == month
    ]
    cal_labels = outcomes_at(cal, cutoff)
    late_open = int(((cal_labels == 1) & (cal["completion_date"] > cutoff)).sum())
    late = int(cal_labels.sum())
    actual = int(outcomes_at(test, last_day(month)).sum())
    baseline = len(test) * late / len(cal)
    return {
        "due": len(due),
        "closed_by_cutoff": sum(row["completion_date"] <= cutoff for row in due),
        "eligible": len(test),
        "late": actual,
        "prior_on_time": len(cal) - late,
        "prior_late_closed": late - late_open,
        "prior_late_open": late_open,
        "prior_records": len(cal),
        "baseline": baseline,
        "absolute_error": abs(baseline - actual),
    }


def evaluate_months(records, start, observed_end, parameters):
    rows, results, skipped = [], [], {}
    first_test = start + MIN_TRAIN_MONTHS + CALIBRATION_MONTHS
    for month in pd.period_range(first_test, observed_end - 3, freq="M"):
        train, cal, test = split_month(records, start, month)
        cutoff = last_day(month - 1)
        y_train = outcomes_at(train, last_day(month - CALIBRATION_MONTHS - 1))
        y_cal = outcomes_at(cal, cutoff)
        if not meets_minimum(y_train, 100):
            skipped[str(month)] = f"training below minimum ({len(train)} records)"
            continue
        if not meets_minimum(y_cal, 50):
            skipped[str(month)] = f"calibration below minimum ({len(cal)} records)"
            continue
        if test.empty:
            skipped[str(month)] = "no eligible test records"
            continue

        model = LGBMClassifier(**parameters)
        model.fit(train.loc[:, list(FEATURES)], y_train.to_numpy(dtype=int))
        if model.classes_.tolist() != [0, 1]:
            raise RuntimeError("Unexpected class order")
        raw_cal = model.predict(cal.loc[:, list(FEATURES)], raw_score=True)
        raw_test = model.predict(test.loc[:, list(FEATURES)], raw_score=True)
        platt = LogisticRegression(solver="lbfgs", C=1.0, max_iter=1000)
        platt.fit(raw_cal.reshape(-1, 1), y_cal.to_numpy(dtype=int))
        probabilities = platt.predict_proba(raw_test.reshape(-1, 1))[:, 1]
        actual = outcomes_at(test, last_day(month)).to_numpy(dtype=int)
        actual_late = int(actual.sum())
        baseline = len(test) * int(y_cal.sum()) / len(cal)
        forecast = float(probabilities.sum())
        sensitivity = month <= observed_end - 6
        rows.append({
            "maturity_month": str(month), "prediction_date": cutoff.isoformat(),
            "train_records": len(train), "calibration_records": len(cal),
            "calibration_late": int(y_cal.sum()), "eligible_records": len(test),
            "actual_late": actual_late, "baseline_forecast": baseline, "ml_forecast": forecast,
            "baseline_absolute_error": abs(baseline - actual_late),
            "ml_absolute_error": abs(forecast - actual_late),
            "included_with_six_tail_months": sensitivity,
        })
        results.append((sensitivity, actual, probabilities))
    return pd.DataFrame(rows), results, skipped


def summarize(monthly, results, *, sensitivity=False):
    if sensitivity:
        monthly = monthly.loc[monthly["included_with_six_tail_months"]]
    if len(monthly) < 2:
        return {"months": len(monthly), "status": "insufficient_months_for_summary"}
    groups = [(y, p) for included, y, p in results if included or not sensitivity]
    actual = np.concatenate([y for y, _ in groups])
    probabilities = np.concatenate([p for _, p in groups])
    predicted = probabilities >= .50
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, average="binary", pos_label=1, zero_division=0,
    )
    metrics = {
        "accuracy": accuracy_score(actual, predicted),
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "roc_auc": float(roc_auc_score(actual, probabilities)) if len(np.unique(actual)) == 2 else None,
    }
    gain = monthly["baseline_absolute_error"] - monthly["ml_absolute_error"]
    best = gain.idxmax()
    return {
        "months": len(monthly), "first": monthly["maturity_month"].iloc[0],
        "last": monthly["maturity_month"].iloc[-1], "records": len(actual),
        "late": int(actual.sum()),
        "baseline_mae": float(monthly["baseline_absolute_error"].mean()),
        "ml_mae": float(monthly["ml_absolute_error"].mean()),
        "baseline_bias": float((monthly["baseline_forecast"] - monthly["actual_late"]).mean()),
        "ml_bias": float((monthly["ml_forecast"] - monthly["actual_late"]).mean()),
        "mae_reduction": float(gain.mean()),
        "ml_wins": int((gain > TIE_TOLERANCE).sum()),
        "ties": int((gain.abs() <= TIE_TOLERANCE).sum()),
        "ml_losses": int((gain < -TIE_TOLERANCE).sum()),
        "largest_ml_gain_month": monthly.at[best, "maturity_month"],
        "largest_ml_gain": float(gain.loc[best]),
        "mae_reduction_without_largest_ml_gain": float(gain.drop(best).mean()),
        "classification": metrics,
        "reaches_0_70": {name: value is not None and value >= .70 for name, value in metrics.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".csv" or args.output.resolve() == args.source.resolve():
        parser.error("Output must be a separate CSV file.")
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    if tuple(metadata["features_order"]) != FEATURES or metadata["feature_dtypes"] != DTYPES:
        raise RuntimeError("Model feature specification mismatch")
    candidate = prepare_historical(args.source)
    records, exclusions = collect_cohorts(candidate)
    start, observed_end, first, last = observed_calendar(candidate)
    june = check_june(candidate, records)
    monthly, results, skipped = evaluate_months(records, start, observed_end, metadata["estimator_parameters"])
    if monthly.empty:
        raise RuntimeError(f"No test months were eligible: {skipped}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    monthly.to_csv(args.output, index=False, float_format="%.17g", lineterminator="\n")
    summary = {
        "source_sha256": candidate.source.sha256, "source_records": len(candidate.rows),
        "first_completion": first.isoformat(), "last_completion": last.isoformat(),
        "calendar_start": str(start), "last_observed_full_month": str(observed_end),
        "qualifying_cohort_records_before_calendar_cut": len(records),
        "cohort_exclusions": exclusions,
        "outside_calendar_records": int((records["month"] < start).sum()),
        "tenor_300_records_in_cohorts": int((records["bi_jangka_waktu"] == 300).sum()),
        "june_2025_check": june, "skipped": skipped,
        "main": summarize(monthly, results),
        "sensitivity": summarize(monthly, results, sensitivity=True),
    }
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
