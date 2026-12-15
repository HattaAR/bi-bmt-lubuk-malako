"""Versioned historical candidates/publications; no DDL or active data changes."""
import json
from decimal import Decimal
from src.database.connection import get_connection
from src.database.active_candidates import active_write_transaction,_insert,_source_id
from src.database.publication_checks import PublicationError,require_admin
from src.etl.historical import (
    VERSION,check_historical_row_dates,historical_content_digest,historical_digest,
    HistoricalCandidate,identical_rows_decision,is_valid_admin_identical_rows_decision,
)

_UNSPECIFIED=object()


def require_historical_storage(cursor):
    cursor.execute("SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='fact_pembiayaan_historis'")
    table=cursor.fetchone()
    cursor.execute("SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='fact_pembiayaan_historis'")
    triggers={r['TRIGGER_NAME'] for r in cursor.fetchall()}
    if not table or table['ENGINE']!='InnoDB' or not {'protect_historical_insert','protect_historical_update','protect_historical_delete'}<=triggers:
        raise ValueError('Skema/perlindungan historis belum lengkap; periksa status migrasi.')


def _verify_identical_decision(cursor,expected):
    decision=expected['audit']['identical_rows_decision']
    registered=identical_rows_decision(expected['source'])
    if registered is not None:
        if decision!=registered:
            raise ValueError('Keputusan bisnis historis tidak cocok dengan sumber/aturan saat ini.')
        return
    if decision is None:
        return
    if (not expected['audit']['duplicate_groups']
            or not is_valid_admin_identical_rows_decision(decision,expected['source'])):
        raise ValueError('Keputusan bisnis historis tidak cocok dengan sumber/aturan saat ini.')
    cursor.execute('SELECT user_id FROM app_users WHERE user_id=%s',(decision['confirmed_by'],))
    if not cursor.fetchone():
        raise ValueError('Keputusan bisnis historis tidak cocok dengan sumber/aturan saat ini.')
    identical={line for group in expected['audit']['duplicate_groups'] for line in group}
    expected_rules={r['source_row_number']:r['rule_code'] for r in expected['findings']
                    if r['rule_code'] in ('historical_identical_values_distinct_records','historical_potential_exact_duplicate')}
    if any(expected_rules.get(line)!='historical_identical_values_distinct_records' for line in identical):
        raise ValueError('Keputusan bisnis historis tidak cocok dengan sumber/aturan saat ini.')


def verify_manifest(cursor,dataset_id,expected):
    """Aggregate reconciliation alone cannot detect swapped dates/raw lineage."""
    cursor.execute('''SELECT source_file_id,source_sheet,source_row_number,realization_date,original_maturity_date,
        completion_date,original_principal,contract_duration_days,eligible,target_late,completion_delay_days,
        date_issues,raw_values FROM fact_pembiayaan_historis WHERE dataset_version_id=%s''',(dataset_id,))
    rows=list(cursor.fetchall())
    for row in rows:
        for key in ('date_issues','raw_values'):row[key]=json.loads(row[key])
    if historical_digest(rows)!=expected['facts_sha256']:raise ValueError('Lineage/fakta historis tidak cocok.')
    audit=HistoricalCandidate(None,sorted(rows,key=lambda r:r['source_row_number'])).audit
    for key in ('duplicate_groups','duplicate_group_count','duplicate_extra_records','identical_records','unique_contracts'):
        if audit[key]!=expected['audit'][key]:raise ValueError('Audit baris identik tidak cocok.')
    _verify_identical_decision(cursor,expected)
    cursor.execute('''SELECT ds.source_file_id,ds.sheet_name,s.file_sha256,s.byte_size FROM dataset_sources ds
        JOIN source_files s USING(source_file_id) WHERE ds.dataset_version_id=%s AND ds.source_role=%s''',(dataset_id,'historical_main'))
    sources=cursor.fetchall()
    if len(sources)!=1:raise ValueError('Hubungan sumber historis tidak konsisten.')
    source=sources[0]
    if (source['sheet_name']!=expected['source']['sheet'] or source['file_sha256']!=expected['source']['sha256']
            or source['byte_size']!=expected['source']['byte_size']
            or any(r['source_file_id']!=source['source_file_id'] or r['source_sheet']!=source['sheet_name'] for r in rows)):
        raise ValueError('Sumber historis tidak cocok.')
    cursor.execute('''SELECT source_file_id,source_row_number,rule_code,severity FROM validation_findings
        WHERE dataset_version_id=%s ORDER BY source_row_number,rule_code''',(dataset_id,))
    findings=cursor.fetchall()
    actual=[{k:r[k] for k in ('source_row_number','rule_code','severity')} for r in findings]
    if (any(r['source_file_id']!=source['source_file_id'] for r in findings)
            or actual!=expected['findings']):raise ValueError('Temuan wajib historis tidak cocok.')


def stored_summary(cursor,dataset_id):
    cursor.execute('''SELECT COUNT(*) AS rows_count,COALESCE(SUM(eligible),0) AS eligible,
        COALESCE(SUM(target_late=1),0) AS late,COALESCE(SUM(original_principal),0) AS original_principal,
        COALESCE(SUM(original_principal IS NULL),0) AS invalid_nominal
        FROM fact_pembiayaan_historis WHERE dataset_version_id=%s''',(dataset_id,))
    row=cursor.fetchone();row['rows']=row.pop('rows_count');return row


def _find_existing_historical(cursor,candidate,report_name):
    cursor.execute('SELECT dataset_version_id,status,scope_description FROM dataset_versions WHERE dataset_kind=%s AND BINARY report_name=BINARY %s',
                   ('historical',report_name))
    matches=list(cursor.fetchall())
    if not candidate.report_metadata:
        return [{'dataset_version_id':r['dataset_version_id'],'status':r['status']} for r in matches]
    matched=[]
    for row in matches:
        try:parsed=json.loads(row['scope_description']) if row.get('scope_description') else {}
        except (ValueError,TypeError):continue
        if isinstance(parsed,dict) and parsed.get('candidate_key')==candidate.key:
            matched.append({'dataset_version_id':row['dataset_version_id'],'status':row['status']})
    return matched


def load_historical(candidate,*,admin_id=None,connection_factory=get_connection,today=None):
    date_blockers=[f for f in check_historical_row_dates(candidate.rows,today=today) if f.severity=='blocking']
    if date_blockers:
        raise ValueError(date_blockers[0].message)
    candidate.verify_source()
    with active_write_transaction(connection_factory=connection_factory) as cursor:
        require_admin(cursor,admin_id,lock=True)
        require_historical_storage(cursor)
        if candidate.admin_identical_decision is not None:
            if (candidate.admin_identical_decision.get('confirmed_by')!=admin_id
                    or not is_valid_admin_identical_rows_decision(candidate.admin_identical_decision,candidate.source.identity())):
                raise ValueError('Konfirmasi baris identik admin tidak valid.')
        report_name=(candidate.report_metadata['report_name'] if candidate.report_metadata
                     else 'historical-candidate:'+candidate.key)
        previous=_find_existing_historical(cursor,candidate,report_name)
        if len(previous)>1:raise ValueError('Identitas historis ganda.')
        if previous:
            d=previous[0]
            if d['status'] not in ('ready','published') or stored_summary(cursor,d['dataset_version_id'])!=candidate.summary:raise ValueError('Kandidat existing tidak konsisten; tidak ditimpa.')
            inspect_historical(cursor,d['dataset_version_id'],admin_id)
            return {**d,'reused':True}
        source_id=_source_id(cursor,candidate.source,uploaded_by=admin_id)
        summary=candidate.summary
        audit=candidate.audit
        identical={line for group in audit['duplicate_groups'] for line in group}
        identical_rule=('identical_values_distinct_records' if audit['identical_rows_decision'] else 'potential_exact_duplicate')
        missing_opt_specs=getattr(candidate,'missing_optional_columns',())
        missing_opt_cols={col for col,_ in missing_opt_specs}
        findings=[]
        for col,_note in missing_opt_specs:
            findings.append(dict(source_row_number=None,rule_code='OPTIONAL_COLUMN_MISSING',severity='warning'))
        for row in candidate.rows:
            rules=row['date_issues']+(['invalid_nominal'] if (row['original_principal'] is None and 'jml_pinjaman' not in missing_opt_cols) else [])
            if row['source_row_number'] in identical:rules=rules+[identical_rule]
            findings.extend(dict(source_row_number=row['source_row_number'],rule_code='historical_'+rule,severity='warning') for rule in rules)
        findings.sort(key=lambda r:(r['source_row_number'] is not None,r['source_row_number'] or 0,r['rule_code']))
        content_sha256=getattr(candidate,'content_sha256','') or historical_content_digest(candidate.rows)
        manifest=dict(summary,audit=audit,facts_sha256=historical_digest(candidate.rows),
                      content_sha256=content_sha256,findings=findings,
                      source=dict(candidate.source.identity(),byte_size=candidate.source.byte_size))
        if getattr(candidate,'sheet_fallback',False):
            manifest['sheet_fallback']=True
        if candidate.report_metadata:
            manifest['candidate_key']=candidate.key
            manifest['report_metadata']=candidate.report_metadata
        dataset=_insert(cursor,'dataset_versions',dict(dataset_kind='historical',report_name=report_name,schema_version=VERSION,
            mapping_version=VERSION,validation_rule_version=VERSION,status='validating',scope_description=json.dumps(manifest,default=str)))
        _insert(cursor,'dataset_sources',dict(dataset_version_id=dataset,source_file_id=source_id,source_role='historical_main',sheet_name=candidate.source.sheet))
        for row in candidate.rows:
            values={k:row[k] for k in ('realization_date','original_maturity_date','completion_date','original_principal','contract_duration_days','eligible','target_late','completion_delay_days')}
            _insert(cursor,'fact_pembiayaan_historis',dict(dataset_version_id=dataset,source_file_id=source_id,source_sheet=candidate.source.sheet,
                source_row_number=row['source_row_number'],**values,date_issues=json.dumps(row['date_issues']),raw_values=json.dumps(row['raw_values'],default=str)))
        for finding in findings:
            if finding['rule_code']=='historical_identical_values_distinct_records':
                if audit['identical_rows_decision'] and audit['identical_rows_decision'].get('source_type')=='admin_ui_confirmation':
                    message='Konfirmasi eksplisit admin (UI): baris identik dikonfirmasi BMT sebagai pembiayaan berbeda. Semua record dan lineage dipertahankan.'
                else:
                    message='Catatan audit: BMT mengonfirmasi pembiayaan berbeda dengan nilai identik. Semua record dan lineage dipertahankan; ID kontrak sumber tidak tersedia.'
            elif finding['rule_code']=='historical_potential_exact_duplicate':
                message='Dugaan baris identik; seluruh record dipertahankan. Identitas kontrak belum terverifikasi; menunggu keputusan BMT.'
            elif finding['rule_code']=='OPTIONAL_COLUMN_MISSING':
                message='Kolom opsional jml_pinjaman tidak ditemukan pada berkas; disimpan NULL dan filter Kelompok Nominal tidak aktif.'
            else:message='Nilai sumber dipertahankan; lihat lineage fakta.'
            _insert(cursor,'validation_findings',dict(dataset_version_id=dataset,source_file_id=source_id,**finding,
                message=message,affected_function='historical_analysis'))
        if stored_summary(cursor,dataset)!=summary:raise ValueError('Rekonsiliasi historis gagal.')
        verify_manifest(cursor,dataset,manifest)
        candidate.verify_source()
        status='ready' if summary['eligible'] else 'invalid'
        cursor.execute('UPDATE dataset_versions SET status=%s WHERE dataset_version_id=%s',(status,dataset))
        return dict(dataset_version_id=dataset,status=status,reused=False)


def inspect_historical(cursor,dataset_id,admin_id=None):
    require_historical_storage(cursor)
    cursor.execute('SELECT * FROM dataset_versions WHERE dataset_version_id=%s',(dataset_id,));version=cursor.fetchone()
    if not version or version['dataset_kind']!='historical' or version['status'] not in ('ready','published') or version['validation_rule_version']!=VERSION:raise ValueError('Kandidat historis belum siap.')
    summary=stored_summary(cursor,dataset_id);expected=json.loads(version['scope_description'])
    if any(Decimal(str(summary[k]))!=Decimal(str(expected[k])) for k in summary):raise ValueError('Rekonsiliasi historis tidak cocok.')
    if not summary['eligible']:raise ValueError('Tidak ada tanggal historis yang layak dianalisis.')
    require_admin(cursor,admin_id,lock=True)
    verify_manifest(cursor,dataset_id,expected)
    cursor.execute('''SELECT cp.publication_id,p.dataset_version_id,d.report_name,p.published_at
        FROM current_publications cp LEFT JOIN dataset_publications p USING(publication_id)
        LEFT JOIN dataset_versions d ON d.dataset_version_id=p.dataset_version_id
        WHERE cp.dataset_kind='historical' FOR UPDATE''')
    previous=cursor.fetchone()
    return dict(dataset_version_id=dataset_id,report_name=version['report_name'],
        report_metadata=expected.get('report_metadata'),status=version['status'],summary=summary,audit=expected['audit'],
        warnings=len(expected['findings']),source=expected['source'],reconciliation='passed',
        previous_publication_id=previous['publication_id'] if previous else None,
        previous_publication=previous,published_by=admin_id)


def publish_historical(dataset_id,admin_id,*,publish=False,expected_current_publication_id=_UNSPECIFIED,
                       identical_rows_confirmed=False,confirmation_note=None,connection_factory=get_connection):
    with active_write_transaction(connection_factory=connection_factory) as cursor:
        result=inspect_historical(cursor,dataset_id,admin_id)
        cursor.execute('SELECT publication_id FROM dataset_publications WHERE dataset_version_id=%s FOR UPDATE',(dataset_id,))
        existing=cursor.fetchone()
        if existing:
            return {**result,**existing,'reused':True,'is_current':result['previous_publication_id']==existing['publication_id']}
        decision=result['audit']['identical_rows_decision']
        has_duplicates=bool(result['audit']['duplicate_groups'])
        decision_ok=bool(decision and decision.get('retain_all_records'))
        can_publish=(not has_duplicates) or decision_ok
        if not publish:
            return {**result,'can_publish':can_publish,'needs_identical_confirmation':has_duplicates and not decision_ok,
                'technical_ready':True,'mode':'preview',
                'publication_blocker':None if can_publish else 'awaiting_bmt_identical_rows'}
        if (expected_current_publication_id is not _UNSPECIFIED
                and result['previous_publication_id']!=expected_current_publication_id):
            raise PublicationError('PREVIEW_STALE','Publikasi historis aktif berubah sejak preview. Periksa preview terbaru sebelum menerbitkan.')
        if not can_publish and not identical_rows_confirmed:
            raise ValueError('Publikasi ditahan: keputusan BMT tentang baris identik belum tersedia.')
        notes=None
        if has_duplicates and not decision_ok and identical_rows_confirmed:
            cursor.execute('SELECT display_name FROM app_users WHERE user_id=%s',(admin_id,))
            admin_row=cursor.fetchone()
            cursor.execute('SELECT UTC_TIMESTAMP() AS now_utc')
            now_utc=cursor.fetchone()['now_utc']
            clean_note=(confirmation_note.strip() if isinstance(confirmation_note,str) else '')
            if len(clean_note)>500:
                raise ValueError('Catatan konfirmasi baris identik maksimal 500 karakter.')
            notes=json.dumps({
                'identical_rows_confirmation':{
                    'confirmed_at':now_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    'confirmed_by':admin_id,
                    'confirmed_by_name':admin_row['display_name'] if admin_row else None,
                    'interpretation':'distinct_financings_equal_values',
                    'retain_all_records':True,
                    'duplicate_group_count':result['audit']['duplicate_group_count'],
                    'duplicate_extra_records':result['audit']['duplicate_extra_records'],
                    'evidence':clean_note or 'Konfirmasi eksplisit admin saat publikasi: baris identik telah dikonfirmasi BMT sebagai catatan terpisah.',
                }
            },ensure_ascii=False)
        pub_values=dict(dataset_version_id=dataset_id,published_by=admin_id,previous_publication_id=result['previous_publication_id'])
        if notes is not None:pub_values['notes']=notes
        identifier=_insert(cursor,'dataset_publications',pub_values)
        cursor.execute("UPDATE dataset_versions SET status='published' WHERE dataset_version_id=%s",(dataset_id,))
        cursor.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES('historical',%s) ON DUPLICATE KEY UPDATE publication_id=%s",(identifier,identifier))
        return {**result,'status':'published','publication_id':identifier,'reused':False,'is_current':True}
