"""Synthetic audit calculations only; no model load or database fixture."""
from datetime import date
from decimal import Decimal

from scripts.audit_lightgbm_readiness import feature_values, metric_consistency, range_comparison


def record(**changes):
    row=dict(recorded_tenor=Decimal('12'),original_principal=Decimal('1200'),
             recorded_margin=Decimal('0.02'),contract_duration_days=120,
             realization_date=date(2024,1,1),maturity_date=date(2024,4,30))
    return row | changes


def test_feature_order_and_units_are_not_rescaled():
    values,issues=feature_values(record())
    assert not issues
    assert list(values)==['bi_jangka_waktu','jml_pinjaman','bi_margin','durasi_kontrak_hari',
                          'nilai_pinjaman_per_hari_kontrak','hari_per_unit_tenor']
    assert list(values.values())==[Decimal('12'),Decimal('1200'),Decimal('0.02'),Decimal(120),Decimal(10),Decimal(10)]


def test_missing_and_zero_divisors_are_distinct_and_not_imputed():
    values,issues=feature_values(record(recorded_tenor=Decimal(0),recorded_margin=None))
    assert values is None
    assert 'tenor_zero_denominator' in issues and 'margin_missing' in issues


def test_dates_and_model_dtype_are_not_silently_corrected():
    values,issues=feature_values(record(contract_duration_days=None,maturity_date=None,
                                      original_principal=Decimal('12.50')))
    assert values is None
    assert {'duration_missing','date_missing','principal_not_int64'} <= set(issues)


def test_nonfinite_negative_and_zero_duration_are_excluded():
    values,issues=feature_values(record(recorded_margin=Decimal('NaN'),contract_duration_days=0))
    assert values is None and {'margin_nonfinite','duration_zero_denominator'} <= set(issues)
    assert 'margin_negative' in feature_values(record(recorded_margin=Decimal('-1')))[1]


def test_evaluation_confusion_matrix_detects_inconsistent_csv():
    metrics=dict(Accuracy=0.8,Precision=0.75,Recall=0.6,F1=2/3,ROC_AUC=0.81)
    metadata=dict(validation=dict(confusion_matrix=[[10,1],[2,3]],test_metrics=metrics),data=dict(test_records=16))
    csv_row=dict(metrics)
    result=metric_consistency(metadata,csv_row)
    assert result['confusion_matrix_matches']['Precision']
    assert not result['confusion_matrix_matches']['Accuracy']
    assert result['csv_matches_metadata']['Accuracy']
    assert result['roc_auc_independently_verified'] is False


def test_envelope_outside_counts_do_not_claim_actual_training_range():
    a,_=feature_values(record());b,_=feature_values(record(recorded_tenor=Decimal(24)))
    report=range_comparison([a,b],[a])
    assert report['outside_any_reference_envelope']==1
    assert report['training_range_status']=='unavailable'
    assert report['actual_training_outside_count'] is None


def test_hash_mismatch_stops_before_database_access():
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from scripts import audit_lightgbm_readiness as audit
    with TemporaryDirectory() as directory:
        root=Path(directory);folder=root/'models/lightgbm_6fitur';folder.mkdir(parents=True)
        (folder/'metadata_model.json').write_text(json.dumps(dict(model_sha256='wrong')),encoding='utf-8')
        for name in ('lightgbm_6fitur.joblib','hasil_evaluasi.csv','versi_library.txt'):
            (folder/name).write_bytes(b'synthetic audit fixture')
        with patch.object(audit,'ROOT',root),patch.object(audit,'database_audit') as database:
            try:audit.main()
            except ValueError as error:assert 'hash mismatch' in str(error)
            else:raise AssertionError('Mismatched artifact was accepted')
            database.assert_not_called()


if __name__=='__main__':
    import unittest
    suite=unittest.TestSuite(unittest.FunctionTestCase(value) for name,value in
                             list(globals().items()) if name.startswith('test_') and callable(value))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
