"""Read-only, aggregate-only artifact/feature audit. Never loads or predicts a model.

Run from the project root: python -m scripts.audit_lightgbm_readiness
The historical envelope is a diagnostic reference, NOT an asserted training range.
"""
import csv
import hashlib
import importlib.metadata
import json
import math
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
import platform

ROOT=Path(__file__).resolve().parents[1]
FEATURES=('bi_jangka_waktu','jml_pinjaman','bi_margin','durasi_kontrak_hari',
          'nilai_pinjaman_per_hari_kontrak','hari_per_unit_tenor')


def feature_values(row):
    """Audit metadata's arithmetic without imputation/unit conversion or inference."""
    issues=[];values={}
    for field,key in (('recorded_tenor','tenor'),('original_principal','principal'),
                      ('recorded_margin','margin'),('contract_duration_days','duration')):
        value=row.get(field)
        if value is None:issues.append(key+'_missing');continue
        try:value=Decimal(str(value))
        except InvalidOperation:issues.append(key+'_invalid');continue
        if not value.is_finite():issues.append(key+'_nonfinite');continue
        values[key]=value
        if value<0:issues.append(key+'_negative')
        if value==0 and key!='margin':
            issues.append(key+('_zero_denominator' if key in ('tenor','duration') else '_zero'))
        if key!='margin' and (value!=value.to_integral_value() or not -(2**63)<=value<2**63):
            issues.append(key+'_not_int64')
    realization,maturity=row.get('realization_date'),row.get('maturity_date')
    if realization is None or maturity is None:issues.append('date_missing')
    elif maturity<realization:issues.append('date_anomaly')
    elif 'duration' in values and values['duration']!=(maturity-realization).days:
        issues.append('duration_date_mismatch')
    if issues:return None,issues
    with localcontext() as context:
        context.prec=50
        vector=(values['tenor'],values['principal'],values['margin'],values['duration'],
                values['principal']/values['duration'],values['duration']/values['tenor'])
    if any(not math.isfinite(float(v)) for v in vector):return None,['float64_nonfinite']
    return dict(zip(FEATURES,vector)),[]


def metric_consistency(metadata,csv_row):
    validation=metadata['validation'];tn,fp=validation['confusion_matrix'][0];fn,tp=validation['confusion_matrix'][1]
    n=tn+fp+fn+tp
    computed=dict(Accuracy=(tn+tp)/n,Precision=tp/(tp+fp),Recall=tp/(tp+fn),F1=2*tp/(2*tp+fp+fn))
    matches=lambda a,b:math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-12)
    return dict(test_count=n,test_count_matches=n==metadata['data']['test_records'],
                computed_from_confusion_matrix=computed,
                confusion_matrix_matches={k:matches(v,validation['test_metrics'][k]) for k,v in computed.items()},
                csv_matches_metadata={k:matches(csv_row[k],v) for k,v in validation['test_metrics'].items()},
                roc_auc_independently_verified=False)


def ranges(vectors):
    return {k:dict(min=min(r[k] for r in vectors),max=max(r[k] for r in vectors)) for k in FEATURES} if vectors else {}


def range_comparison(active,reference):
    envelope=ranges(reference);counts=Counter();outside=0
    for row in active:
        flags=[key for key,value in row.items() if key in envelope and
               (value<envelope[key]['min'] or value>envelope[key]['max'])]
        counts.update(flags);outside+=bool(flags)
    return dict(training_range_status='unavailable',actual_training_outside_count=None,
                reference_kind='published_historical_after_tenor_300_exclusion_not_verified_training_split',
                reference_records=len(reference),active_numeric_valid_records=len(active),
                active_ranges=ranges(active),reference_ranges=envelope,
                outside_any_reference_envelope=outside if envelope else None,
                outside_by_feature=dict(counts))


def database_audit():
    from src.database.connection import get_connection
    from src.database.active_portfolio import current_active_publication
    connection=get_connection()
    try:
        connection.rollback()
        with connection.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
            q.execute('START TRANSACTION READ ONLY')
            publication=current_active_publication(q)
            if not publication:return dict(status='no_active_publication')
            version=publication['dataset_version_id']
            q.execute('''SELECT ds.source_role,ds.sheet_name,s.original_filename,s.file_sha256
                FROM dataset_sources ds JOIN source_files s USING(source_file_id)
                WHERE ds.dataset_version_id=%s ORDER BY ds.source_role''',(version,))
            sources=list(q.fetchall())
            q.execute('''SELECT f.source_row_number,f.recorded_tenor,f.original_principal,f.recorded_margin,
                f.contract_duration_days,f.model_input_status,f.installment_unit_code,
                r.full_date AS realization_date,t.full_date AS maturity_date
                FROM fact_pembiayaan_aktif f
                LEFT JOIN dim_tanggal r ON r.date_key=f.realization_date_key
                LEFT JOIN dim_tanggal t ON t.date_key=f.maturity_date_key
                WHERE f.dataset_version_id=%s ORDER BY f.source_row_number''',(version,))
            active=list(q.fetchall())
            q.execute('''SELECT source_row_number,rule_code FROM validation_findings
                WHERE dataset_version_id=%s AND rule_code IN (%s,%s)''',
                (version,'MATURITY_BEFORE_REALIZATION','DATE_INVALID'))
            date_findings=list(q.fetchall())
            q.execute('''SELECT cp.publication_id,p.dataset_version_id FROM current_publications cp
                JOIN dataset_publications p USING(publication_id) WHERE cp.dataset_kind=%s''',('historical',))
            historical_publication=q.fetchone();historical=[]
            if historical_publication:
                q.execute('''SELECT raw_values,original_principal,contract_duration_days,
                    realization_date,original_maturity_date AS maturity_date,eligible
                    FROM fact_pembiayaan_historis WHERE dataset_version_id=%s''',
                    (historical_publication['dataset_version_id'],))
                historical=list(q.fetchall())
        valid=[];counts=Counter();blocked=[];vectors_by_row={}
        for row in active:
            vector,issues=feature_values(row)
            if vector:
                valid.append(vector);vectors_by_row[row['source_row_number']]=vector
            else:
                counts.update(issues)
                blocked.append(dict(excel_row=row['source_row_number'],reasons=issues))
        reference=[];historical_issues=Counter();tenor_300=0
        for row in historical:
            raw=json.loads(row.pop('raw_values'))
            row['recorded_tenor']=raw.get('bi_jangka_waktu',{}).get('value')
            row['recorded_margin']=raw.get('bi_suku_bunga',{}).get('value')
            if Decimal(str(row['recorded_tenor']))==300:tenor_300+=1;continue
            vector,issues=feature_values(row)
            if vector and row['eligible']:reference.append(vector)
            else:historical_issues.update(issues or ['historical_dates_ineligible'])
        envelope=ranges(reference)
        outside_rows=[]
        for line,vector in vectors_by_row.items():
            fields=[k for k,v in vector.items() if k in envelope and
                    (v<envelope[k]['min'] or v>envelope[k]['max'])]
            if fields:outside_rows.append(dict(excel_row=line,features=fields,
                observed={key:vector[key] for key in fields},
                reference={key:envelope[key] for key in fields}))
        missing_by_field={key:sum(row[field] is None for row in active) for key,field in
                          (('tenor','recorded_tenor'),('principal','original_principal'),
                           ('margin','recorded_margin'),('duration','contract_duration_days'))}
        zero_divisors={key:sum(row[field]==0 for row in active) for key,field in
                       (('tenor','recorded_tenor'),('duration','contract_duration_days'))}
        return dict(status='audited_not_scoring_ready',publication=publication,sources=sources,
                    records=len(active),numeric_valid=len(valid),numeric_invalid=len(blocked),
                    semantic_eligibility='definitions_units_user_confirmed_20261104_maturity_revision_history_unknown',
                    semantic_confirmation=dict(source='user_statement',confirmed_on='2026-11-04',
                        definitions_and_units_equal=True,maturity_revision_history='unknown',independently_verified=False),
                    confirmed_scoring_eligible=0,issue_counts=dict(counts),invalid_records=blocked,
                    date_findings=date_findings,missing_by_field=missing_by_field,
                    zero_denominators=zero_divisors,outside_reference_rows=outside_rows,
                    existing_model_input_status=dict(Counter(r['model_input_status'] for r in active)),
                    active_installment_units=dict(Counter(str(r['installment_unit_code']) for r in active)),
                    active_tenor_counts=dict(sorted(Counter(str(r['recorded_tenor']) for r in active).items())),
                    historical_publication=historical_publication,historical_records=len(historical),
                    historical_excluded_tenor_300=tenor_300,historical_numeric_issues=dict(historical_issues),
                    ranges=range_comparison(valid,reference))
    finally:
        try:connection.rollback()
        finally:connection.close()


def main():
    folder=ROOT/'models/lightgbm_6fitur'
    metadata=json.loads((folder/'metadata_model.json').read_text(encoding='utf-8'))
    artifact_names=('lightgbm_6fitur.joblib','metadata_model.json','hasil_evaluasi.csv','versi_library.txt')
    hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in artifact_names}
    if hashes['lightgbm_6fitur.joblib']!=metadata['model_sha256']:raise ValueError('Model hash mismatch; audit stopped')
    assert metadata['features_order']==list(FEATURES),'Unexpected feature specification'
    lines=(folder/'versi_library.txt').read_text(encoding='utf-8').splitlines()
    export_versions=dict(line.split('==',1) for line in lines if '==' in line)
    assert export_versions==metadata['environment']['packages']
    assert lines[0].split(':',1)[1].strip()==metadata['environment']['python']
    environment={}
    for package,export in export_versions.items():
        try:installed=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:installed=None
        environment[package]=dict(export=export,installed=installed,exact_match=export==installed)
    with (folder/'hasil_evaluasi.csv').open(encoding='utf-8',newline='') as source:csv_rows=list(csv.DictReader(source))
    assert len(csv_rows)==1 and csv_rows[0]['Model']=='LightGBM' and csv_rows[0]['Fitur']=='6'
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),artifact_hashes=hashes,model_hash_matches=True,
                metadata_checks=dict(version_file_matches=True,
                    declared_classes_match_project=metadata['classes_order']==[0,1] and metadata['positive_class']==1,
                    confusion_labels_match=metadata['validation']['confusion_matrix_labels']==[0,1],
                    train_plus_test_matches=metadata['data']['train_records']+metadata['data']['test_records']==metadata['data']['model_records'],
                    feature_dtypes=metadata['feature_dtypes']),
                python=dict(export=metadata['environment']['python'],installed=platform.python_version()),
                environment=environment,estimator_loaded=False,predictions_executed=False,
                estimator_inspection='blocked_by_missing_runtime_libraries_and_version_differences',
                declared_features=metadata['features_order'],declared_classes=metadata['classes_order'],
                declared_positive_class=metadata['positive_class'],
                evaluation=metric_consistency(metadata,csv_rows[0]),database=database_audit())
    output=ROOT/'docs/screenshots/model-readiness';output.mkdir(parents=True,exist_ok=True)
    (output/'audit.json').write_text(json.dumps(report,indent=2,default=str,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,default=str,ensure_ascii=False))


if __name__=='__main__':main()
