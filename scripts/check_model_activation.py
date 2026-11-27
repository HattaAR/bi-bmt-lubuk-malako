"""Primary-env activation checks. Tests write only new synthetic databases.

verify-records is an explicitly authorized operator read, not a login/session
bypass: it never creates a production auth session or loads portfolio-wide scores.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/model-local-activation'


def run_tests():
    os.environ['BI_BMT_MYSQL_TESTS']='1'
    os.environ['BI_BMT_TEST_DB']='bi_bmt_test_model_activation_guard'
    names=[
        'tests.test_model_inference','tests.test_model_features',
        'tests.test_model_ui.ModelUIContracts','tests.test_runtime_launch',
        'tests.test_auth_session','tests.test_browser_sessions','tests.test_browser_relogin_ui',
        'tests.test_auth_mysql.AuthMySQLTests.test_active_single_and_explicit_dual_roles',
        'tests.test_auth_mysql.AuthMySQLTests.test_wrong_missing_inactive_and_roleless_login_have_same_error',
        'tests.test_auth_mysql.AuthMySQLTests.test_guard_detects_role_revocation_and_disabled_account',
        'tests.test_monitoring.MonitoringTests.test_filters_combination_and_literal_search',
        'tests.test_monitoring.MonitoringTests.test_summary_overlap_and_all_scope',
        'tests.test_monitoring.MonitoringTests.test_maturity_both_directions_pagination_and_detail',
        'tests.test_methodology.MethodologyEvidenceTests',
        'tests.test_methodology_redesign.MethodologyPresentationTests',
        'tests.test_simulation.SimulationMathTests',
    ]
    stream=io.StringIO();result=None;retired=[]
    try:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    finally:
        from tests.test_auth_mysql import AuthMySQLTests
        from tests.test_monitoring import MonitoringTests
        from tests.mysql_support import get_test_connection,test_database_name
        for cls in (AuthMySQLTests,MonitoringTests):
            if not hasattr(cls,'db_name'):continue
            name=test_database_name(cls.db_name)
            with get_test_connection(database=name) as c:
                with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0,password_hash=NULL')
                c.commit()
            retired.append(name)
        (OUT/'tests.log').write_text(stream.getvalue(),encoding='utf-8')
        if result:
            report=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                        skipped=len(result.skipped),retired_test_databases=retired)
            (OUT/'tests.json').write_text(json.dumps(report,indent=2))
            print(json.dumps({k:report[k] for k in ('tests','failures','errors','skipped')}))
    if not result or not result.wasSuccessful():
        print(stream.getvalue());raise SystemExit(1)


def verify_records():
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env',override=False)
    from src.services.model_ui import enabled,engine
    from src.database.connection import get_connection
    from src.database.active_portfolio import current_active_publication
    from src.database.active_review import financing_code
    from src.database.model_input import read_model_record
    if os.getenv('DB_NAME')!='bi_bmt' or not enabled():raise ValueError('Local activation is not configured')
    selected=[]
    with get_connection() as c:
        c.rollback()
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY')
            pub=current_active_publication(q)
            if pub is None:raise ValueError('No active publication')
            for condition in ("model_input_status<>'ineligible'","model_input_status='ineligible'"):
                q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s AND '+condition+' ORDER BY active_fact_id LIMIT 1',(pub['dataset_version_id'],))
                row=q.fetchone()
                if row:selected.append(row['active_fact_id'])
        c.rollback()
    model=engine()
    if model._model is None:raise ValueError('Model unavailable in primary environment')
    outcomes=[]
    for fact in selected:
        code=financing_code(pub['dataset_version_id'],fact)
        args=dict(detail_code=code,expected_publication_id=pub['publication_id'])
        record=read_model_record(**args)
        if record is None:raise ValueError('Publication changed; stop operator verification')
        result=model.predict([record])[0]
        if read_model_record(**args)!=record:raise ValueError('Record changed; stop operator verification')
        if (result.record_id,result.dataset_id)!=(record.record_id,record.dataset_id):
            raise ValueError('Result identity mismatch')
        if result.status!='scored' and result.class_1_score is not None:
            raise ValueError('Ineligible record returned a score')
        # Retain verification facts only, never persist production scores.
        outcomes.append(dict(financing_code=code,status=result.status,
                             score_available=result.class_1_score is not None,
                             score_is_none=result.class_1_score is None,
                             identity_matches=True,reasons=result.reasons,limitations=result.limitations))
    report=dict(database='bi_bmt',publication_id=pub['publication_id'],dataset_id=pub['dataset_version_id'],
                selected_records=len(outcomes),outcomes=outcomes,bulk_scoring=False,predictions_stored=False,
                verification_path='authorized operator reader/service; no production login impersonation',
                production_browser_login_performed=False)
    (OUT/'production-read-only.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(selected_records=len(outcomes),statuses=[r['status'] for r in outcomes],
                         predictions_stored=False,production_browser_login_performed=False)))


def finalize_activation():
    """Check existing evidence/config/integrity, without running inference again."""
    import importlib.metadata
    import socket
    import subprocess
    from dotenv import dotenv_values
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name

    backup=ROOT/json.loads((OUT/'backup-location.json').read_text())['path']
    before=json.loads((backup/'before.json').read_text())
    recovery=json.loads((backup/'recovery.json').read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    files=before['files']
    checks=dict(protected_files_unchanged=all(sha(ROOT/n)==h for n,h in files.items()
                    if n!='requirements.txt'),git_index_unchanged=sha(ROOT/'.git/index')==before['git_index'])
    old=dotenv_values(backup/'.env.before');new=dotenv_values(ROOT/'.env')
    checks['only_two_config_flags_changed']={k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}=={
        'BI_BMT_MODEL_UI_ENABLED','BI_BMT_MODEL_UI_DATABASE'}
    checks['config_backup_unchanged']=sha(backup/'.env.before')==recovery['config_backup_sha256']
    checks['rollback_wheels_unchanged']=all(sha(backup/'wheels'/n)==h for n,h in recovery['rollback_wheels'].items())

    # Same entrypoint/create_app as dev.cmd, but never bind a server or log in.
    from scripts.run_dashboard import create_app,launch_options
    create_app(port=8501,development=True)
    options=launch_options(port=8501,development=True)
    from src.database.connection import get_connection
    with get_connection() as c:
        c.rollback()
    from src.services.model_ui import enabled
    checks['launcher_local_config_loaded']=enabled() and os.getenv('DB_NAME')=='bi_bmt'
    checks['launcher_port_8501']=options['server.port']==8501
    from scripts.model_ui_fixture import production_fingerprint
    checks['production_fingerprint_unchanged']=production_fingerprint()==before['production']

    packages={canonicalize_name(d.metadata['Name']):d.version for d in importlib.metadata.distributions()}
    integration=json.loads((ROOT/'docs/screenshots/model-inference/environment.json').read_text())['packages']
    target={canonicalize_name(r['name']):r['version'] for r in integration}
    checks['package_versions_match_integration']=packages==target
    previous={canonicalize_name(r['name']):r['version'] for r in before['packages']}
    delta=sorted(n for n in packages.keys()|previous.keys() if packages.get(n)!=previous.get(n))
    checks['exactly_nine_package_changes']=set(delta)=={
        'lightgbm','scikit-learn','scipy','numpy','pandas','python-dateutil','pytz','threadpoolctl','tzdata'}
    requirements=[]
    for file in (ROOT/'requirements.txt',ROOT/'requirements/model-local-delta.txt'):
        for line in file.read_text().splitlines():
            line=line.strip()
            if line and not line.startswith(('#','-r')):requirements.append(Requirement(line))
    checks['declared_requirements_satisfied']=all(packages.get(canonicalize_name(r.name)) in r.specifier
        for r in requirements if r.marker is None or r.marker.evaluate())
    paths=['.env',backup.relative_to(ROOT).as_posix(),*[
        n for n in files if n.startswith(('data/raw/','models/'))]]
    ignored=subprocess.run(['git','check-ignore','--stdin','-z'],input=('\0'.join(paths)+'\0').encode(),
        cwd=ROOT,capture_output=True,check=False)
    checks['private_paths_ignored']=set(ignored.stdout.decode().rstrip('\0').split('\0'))==set(paths)
    tracked=subprocess.run(['git','ls-files','--',*paths],cwd=ROOT,capture_output=True,text=True,check=True)
    checks['private_paths_not_tracked']=not tracked.stdout.strip()
    sourcepaths=['scripts/check_model_activation.py','requirements/model-local-delta.txt']
    sourceignored=subprocess.run(['git','check-ignore','--',*sourcepaths],cwd=ROOT,capture_output=True,text=True)
    checks['verification_source_not_ignored']=sourceignored.returncode==1 and not sourceignored.stdout

    test_report=json.loads((OUT/'tests.json').read_text())
    checks['existing_72_tests_passed']=(test_report['tests']==72 and
        all(test_report[k]==0 for k in ('failures','errors','skipped')))
    from tests.mysql_support import get_test_connection,test_database_name
    retired=True
    for name in test_report['retired_test_databases']:
        with get_test_connection(database=test_database_name(name)) as c:
            with c.cursor() as q:
                q.execute('START TRANSACTION READ ONLY')
                q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                retired=retired and q.fetchone()['n']==0
            c.rollback()
    checks['synthetic_credentials_retired']=retired
    evidence=json.loads((OUT/'production-read-only.json').read_text())
    checks['two_record_evidence_verified']=([r['status'] for r in evidence['outcomes']]==['scored','invalid_input']
        and evidence['outcomes'][0]['score_available'] and evidence['outcomes'][1]['score_is_none']
        and bool(evidence['outcomes'][1]['reasons'])
        and all('class_1_score' not in r for r in evidence['outcomes']))
    from src.database.model_input import read_model_record
    from src.database.active_portfolio import current_active_publication
    mapping_matches=True
    with get_connection() as c:
        with c.cursor() as q:
            q.execute('START TRANSACTION READ ONLY')
            pub=current_active_publication(q)
            for outcome in evidence['outcomes']:
                record=read_model_record(detail_code=outcome['financing_code'],
                    expected_publication_id=evidence['publication_id'])
                if record is None:
                    mapping_matches=False
                    continue
                q.execute('SELECT original_principal FROM fact_pembiayaan_aktif '
                    'WHERE active_fact_id=%s AND dataset_version_id=%s',
                    (record.record_id,record.dataset_id))
                fact=q.fetchone()
                mapping_matches=mapping_matches and bool(fact) and (
                    record.dataset_id==evidence['dataset_id'] and
                    record.values['jml_pinjaman']==fact['original_principal'] and
                    outcome['financing_code'].endswith('-'+str(record.record_id).zfill(6)))
            checks['two_records_snapshot_and_original_principal']=bool(pub) and mapping_matches and (
                pub['publication_id']==evidence['publication_id'] and
                pub['dataset_version_id']==evidence['dataset_id'])
        c.rollback()
    with socket.socket() as probe:port_active=probe.connect_ex(('127.0.0.1',8501))==0
    report=dict(checks=checks,changed_packages=delta,port_8501_listening=port_active,
        production_browser_login_performed=False,production_inference_repeated=False,
        requirements_intentionally_changed=True,config_intentionally_changed=True)
    (OUT/'integrity-after.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if not all(checks.values()):raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('test','verify-records','finalize'))
    args=p.parse_args()
    if Path(sys.prefix).resolve()!=(ROOT/'.venv').resolve():raise ValueError('Use primary environment for activation checks')
    OUT.mkdir(parents=True,exist_ok=True)
    {'test':run_tests,'verify-records':verify_records,'finalize':finalize_activation}[args.action]()
