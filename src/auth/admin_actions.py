"""Admin-only operations; fresh guards and identity derived from session, never UI."""
from dataclasses import replace
import hashlib
from bmt_server.sessions import REGISTRY
from src.auth.session import require_role
from src.database.connection import get_connection
from src.services.admin_upload import (
    MetadataValidationError,UploadFormatError,
    prepare_upload,prepare_historical_upload,normalize_metadata,normalize_historical_metadata,
    materialize_candidate_sources,safe_filename,
    sync_inputs,input_key,
)
from src.etl.active_candidate import CandidateValidationError,Finding,active_content_digest
from src.etl.historical import build_historical_findings,make_admin_identical_rows_decision
from src.etl.validate_active import MissingRequiredColumnsError


def _duplicate_finding(match):
    pub_id=match['publication_id']
    report=match.get('report_name') or f"Dataset #{match['dataset_version_id']}"
    if match['scope']=='current':
        return Finding(
            'DUPLICATE_CURRENT_PUBLICATION',
            'blocking',
            None,
            None,
            None,
            f"Isi data identik dengan versi yang sedang tayang (Publikasi #{pub_id} · {report}). Mengunggah ulang data yang sama persis tidak menghasilkan perubahan pada dashboard. Tidak perlu mengunggah ulang; pilih berkas baru jika memang ada pembaruan data.",
            'publication',
        )
    return Finding(
        'DUPLICATE_HISTORICAL_PUBLICATION',
        'blocking',
        None,
        None,
        None,
        f"Isi data identik dengan versi lama di riwayat (Publikasi #{pub_id} · {report}). Versi ini sudah tersimpan di database sehingga tidak perlu dimuat ulang sebagai duplikat. Gunakan fitur 'Aktifkan Kembali (Rollback)' di halaman Riwayat Unggahan jika ingin menayangkannya kembali.",
        'publication',
    )


def _friendly_value_error(error,dataset_kind):
    raw=str(error)
    if 'nama kolom berulang setelah normalisasi' in raw:
        return (
            'Terdapat nama kolom duplikat setelah normalisasi header (misalnya dua kolom dengan nama atau alias yang sama). '
            'Sistem menolak header ganda agar pemetaan data tidak ambigu. '
            'Hapus atau ubah salah satu nama kolom duplikat pada baris header Excel lalu unggah ulang.'
        )
    if 'tidak ada baris data' in raw or 'kosong' in raw:
        return (
            'Sheet yang dibaca kosong atau tidak memiliki baris data di bawah baris header. '
            'Sistem memerlukan minimal 1 baris data pembiayaan untuk diproses. '
            'Pastikan berkas ekspor berisi baris data lalu unggah ulang.'
        )
    if dataset_kind=='historical':
        return (
            'Berkas historis tidak dapat dibaca atau strukturnya tidak sesuai. '
            'Pastikan berkas Excel (.xls/.xlsx) memuat kolom wajib tgl_realisasi, tgl_jatuh_tempo, dan tgl_akhir_trans tanpa formula, lalu unggah ulang.'
        )
    return (
        'Berkas pembiayaan aktif tidak dapat dibaca atau strukturnya tidak sesuai. '
        'Pastikan berkas Excel (.xls/.xlsx) memuat 9 kolom wajib aktif tanpa formula dan hanya memiliki 1 sheet (atau sheet bernama SQLRESULT), lalu unggah ulang.'
    )


def validate_upload(state,name,contents,values,*,dataset_kind='active',check_duplicates=True,connection_factory=None,today=None,**options):
    require_role(state,'admin')
    if dataset_kind not in ('active','historical'):
        raise ValueError('Jenis dataset unggahan tidak didukung.')
    fingerprint_values={k:str(v) if v is not None else None for k,v in values.items()}
    fingerprint_values['_dataset_kind']=dataset_kind
    key=input_key(name,contents,fingerprint_values)
    # Input fingerprint includes even invalid metadata so old results cannot survive.
    flow=sync_inputs(state,key)
    flow.clear();flow.update(input_key=key,dataset_kind=dataset_kind,stage=2)
    if today is not None:
        flow['today']=today
    conn_factory=connection_factory or get_connection
    affected='historical_analysis' if dataset_kind=='historical' else 'etl_active'
    if dataset_kind=='historical':
        try:
            metadata=normalize_historical_metadata(values,today=today)
            candidate=prepare_historical_upload(name,contents,metadata,today=today,stage=False,**options)
            findings=list(build_historical_findings(candidate,today=today))
            has_blocking=any(f.severity=='blocking' for f in findings)
        except MetadataValidationError as error:
            flow.update(
                valid=False,
                findings=[
                    Finding(item['rule_code'],'blocking',None,None,item['field'],item['message'],affected)
                    for item in error.errors
                ],
            )
        except UploadFormatError as error:
            flow.update(
                valid=False,
                findings=[Finding(error.rule_code,'blocking',None,None,error.field_name,str(error),affected)],
            )
        except MissingRequiredColumnsError as error:
            missing_list=', '.join(error.missing_columns)
            flow.update(
                valid=False,
                column_mapping=error.column_mapping,
                findings=[Finding(
                    'REQUIRED_COLUMN_MISSING','blocking',None,None,missing_list,
                    f"Kolom wajib historis tidak ditemukan pada sheet '{error.sheet_name}': {missing_list}. Ketiga kolom tanggal wajib diperlukan untuk menilai keterlambatan dan durasi akad. Lengkapi atau perbaiki nama kolom tersebut pada berkas Excel lalu unggah ulang.",
                    affected,
                )],
            )
        except ValueError as error:
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,_friendly_value_error(error,'historical'),affected)])
        except OSError:
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,
                'Berkas historis gagal dibaca oleh sistem penyimpanan sementara. Coba simpan ulang berkas Excel dan unggah kembali.',affected)])
        else:
            if check_duplicates and not has_blocking:
                from src.database.upload_duplicates import find_duplicate_publication
                duplicate=find_duplicate_publication(
                    'historical',
                    file_sha256=candidate.source.sha256,
                    content_sha256=candidate.content_sha256,
                    connection_factory=conn_factory,
                )
                if duplicate:
                    findings.insert(0,_duplicate_finding(duplicate))
                    has_blocking=True
            flow.update(
                valid=not has_blocking,
                candidate=candidate,
                column_mapping=candidate.column_mapping,
                findings=findings,
                materialized=False,
            )
            if not has_blocking:
                flow['_pending_stage']=dict(
                    name=safe_filename(name),
                    contents=contents,
                    storage_root=options.get('storage_root'),
                )
    else:
        try:
            metadata=normalize_metadata(values,today=today)
            candidate=prepare_upload(name,contents,metadata,connection_factory=conn_factory,today=today,stage=False,**options)
        except MetadataValidationError as error:
            flow.update(
                valid=False,
                findings=[
                    Finding(item['rule_code'],'blocking',None,None,item['field'],item['message'],affected)
                    for item in error.errors
                ],
            )
        except UploadFormatError as error:
            flow.update(
                valid=False,
                findings=[Finding(error.rule_code,'blocking',None,None,error.field_name,str(error),affected)],
            )
        except MissingRequiredColumnsError as error:
            missing_list=', '.join(error.missing_columns)
            flow.update(
                valid=False,
                column_mapping=error.column_mapping,
                findings=[Finding(
                    'REQUIRED_COLUMN_MISSING','blocking',None,None,missing_list,
                    f"Kolom wajib pembiayaan aktif tidak ditemukan pada sheet '{error.sheet_name}': {missing_list}. Seluruh 9 kolom wajib diperlukan untuk perhitungan KPI, NPF, dan segmentasi. Lengkapi atau perbaiki nama kolom tersebut pada berkas Excel lalu unggah ulang.",
                    affected,
                )],
            )
        except CandidateValidationError as error:
            flow.update(
                valid=False,
                column_mapping=getattr(error,'column_mapping',None),
                findings=list(error.findings) or [Finding('INPUT_INVALID','blocking',None,None,None,str(error),affected)],
            )
        except ValueError as error:
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,_friendly_value_error(error,'active'),affected)])
        except OSError:
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,
                'Berkas pembiayaan aktif gagal dibaca oleh sistem penyimpanan sementara. Coba simpan ulang berkas Excel dan unggah kembali.',affected)])
        else:
            findings=list(candidate.findings)
            has_blocking=any(f.severity=='blocking' for f in findings)
            if check_duplicates and not has_blocking:
                from src.database.upload_duplicates import find_duplicate_publication
                duplicate=find_duplicate_publication(
                    'active',
                    file_sha256=candidate.active_source.sha256,
                    content_sha256=candidate.content_sha256,
                    core_content_sha256=active_content_digest(candidate.rows,include_installment=False),
                    connection_factory=conn_factory,
                )
                if duplicate:
                    findings.insert(0,_duplicate_finding(duplicate))
                    has_blocking=True
            flow.update(
                valid=not has_blocking,
                candidate=candidate,
                column_mapping=candidate.column_mapping,
                findings=findings,
                materialized=False,
            )
            if not has_blocking:
                flow['_pending_stage']=dict(
                    name=safe_filename(name),
                    contents=contents,
                    reference_path=options.get('reference_path'),
                    storage_root=options.get('storage_root'),
                )
    require_role(state,'admin')
    return flow


def _validated(state):
    flow=state.get('admin_workflow',{})
    if not flow.get('valid') or 'candidate' not in flow:raise ValueError('Lakukan pemeriksaan valid sebelum melanjutkan.')
    if not flow.get('materialized',True):
        pending=flow.get('_pending_stage')
        if not pending:
            raise ValueError('Berkas unggahan tidak tersedia; lakukan pemeriksaan ulang.')
        expected=flow['candidate'].source.sha256 if flow.get('dataset_kind')=='historical' else flow['candidate'].active_source.sha256
        if hashlib.sha256(pending['contents']).hexdigest()!=expected:
            raise ValueError('Sumber berubah setelah validasi.')
        return flow
    if flow.get('dataset_kind')=='historical':
        flow['candidate'].verify_source()
    else:
        flow['candidate'].verify_sources()
    return flow


def load_upload(state,*,warnings_acknowledged=False,identical_rows_confirmed=False,identical_rows_note=None,connection_factory=None):
    principal=require_role(state,'admin');flow=_validated(state)
    if any(f.severity=='warning' for f in flow['findings']) and not warnings_acknowledged:
        raise ValueError('Tinjau dan akui batas penggunaan warning sebelum memuat kandidat.')
    materialize_candidate_sources(flow)
    if flow.get('dataset_kind')=='historical':
        candidate=flow['candidate']
        audit=candidate.audit
        if audit['duplicate_groups'] and audit['identical_rows_decision'] is None and identical_rows_confirmed:
            decision=make_admin_identical_rows_decision(
                candidate.source.identity(),
                admin_id=principal.user_id,
                admin_name=principal.display_name,
                evidence=identical_rows_note,
            )
            candidate=replace(candidate,admin_identical_decision=decision)
            flow['candidate']=candidate
            flow['findings']=build_historical_findings(candidate,today=flow.get('today'))
        from src.database.historical import load_historical
        result=load_historical(candidate,admin_id=principal.user_id,
                               connection_factory=connection_factory or get_connection,
                               today=flow.get('today'))
    else:
        from src.database.active_candidates import load_candidate
        result=load_candidate(flow['candidate'],admin_user_id=principal.user_id,
                              connection_factory=connection_factory or get_connection)
    require_role(state,'admin')
    flow['loaded']=result
    return result


def preview_upload(state,*,connection_factory=None):
    principal=require_role(state,'admin');flow=_validated(state)
    if 'loaded' not in flow:raise ValueError('Muat kandidat secara eksplisit dahulu.')
    if flow.get('dataset_kind')=='historical':
        from src.database.historical import publish_historical
        result=publish_historical(flow['loaded']['dataset_version_id'],principal.user_id,publish=False,
                                  connection_factory=connection_factory or get_connection)
    else:
        from src.database.publications import preview_active_candidate
        result=preview_active_candidate(flow['loaded'].dataset_version_id,published_by=principal.user_id,
                                        connection_factory=connection_factory or get_connection)
    require_role(state,'admin')
    flow['preview']=result;flow['stage']=3
    state['admin_publish_ack']=False
    state['admin_publish_identical_ack']=False
    return result


def publish_upload(state,*,confirmed=False,identical_rows_confirmed=False,identical_rows_note=None,connection_factory=None):
    principal=require_role(state,'admin');flow=_validated(state)
    preview=flow.get('preview')
    if flow.get('dataset_kind')=='historical':
        can_proceed=bool(preview and (preview.get('can_publish') or (preview.get('needs_identical_confirmation') and identical_rows_confirmed)))
        if not confirmed or not preview or not can_proceed:
            raise ValueError('Preview yang lolos dan konfirmasi admin (termasuk konfirmasi baris identik bila ada) wajib sebelum publikasi.')
        if preview.get('published_by')!=principal.user_id:raise ValueError('Preview harus dibuat oleh admin sesi ini.')
        from src.database.historical import publish_historical
        result=publish_historical(
            flow['loaded']['dataset_version_id'],
            principal.user_id,
            publish=True,
            expected_current_publication_id=preview['previous_publication_id'],
            identical_rows_confirmed=identical_rows_confirmed,
            confirmation_note=identical_rows_note,
            connection_factory=connection_factory or get_connection,
        )
    else:
        if not confirmed or not preview or not preview['can_publish']:
            raise ValueError('Preview yang lolos dan konfirmasi admin wajib sebelum publikasi.')
        if preview.get('published_by')!=principal.user_id:raise ValueError('Preview harus dibuat oleh admin sesi ini.')
        from src.database.publications import publish_active_candidate
        previous=preview['previous_publication']
        result=publish_active_candidate(flow['loaded'].dataset_version_id,principal.user_id,
            connection_factory=connection_factory or get_connection,
            expected_current_publication_id=previous['publication_id'] if previous else None)
    require_role(state,'admin')
    flow['published']=result
    return result


def read_admin_history(state,*,connection_factory=None,**filters):
    require_role(state,'admin')
    from src.database.upload_history import get_upload_history
    result=get_upload_history(connection_factory=connection_factory or get_connection,**filters)
    require_role(state,'admin')
    return result


def read_admin_history_detail(state,dataset_id,*,connection_factory=None):
    require_role(state,'admin')
    from src.database.upload_history import get_upload_detail
    result=get_upload_detail(dataset_id,connection_factory=connection_factory or get_connection)
    require_role(state,'admin')
    return result


def reactivate_admin_publication(state,publication_id,*,dataset_kind=None,expected_current_publication_id=None,
                                 confirmed=False,reason=None,connection_factory=None):
    principal=require_role(state,'admin')
    if not confirmed:
        raise ValueError('Konfirmasi eksplisit admin wajib dicentang sebelum mengaktifkan kembali publikasi.')
    from src.database.publications import reactivate_publication
    result=reactivate_publication(
        publication_id,
        principal.user_id,
        dataset_kind=dataset_kind,
        expected_current_publication_id=expected_current_publication_id,
        reason=reason,
        connection_factory=connection_factory or get_connection,
    )
    require_role(state,'admin')
    return result


def read_admin_users(state,*,search='',role=None,status=None,connection_factory=None):
    require_role(state,'admin')
    from src.database.user_management import list_users
    result=list_users(search=search,role=role,status=status,connection_factory=connection_factory or get_connection)
    require_role(state,'admin')
    return result


def create_admin_user(state,*,username,display_name,password,confirm_password,role_code,connection_factory=None):
    principal=require_role(state,'admin')
    from src.database.user_management import create_user
    result=create_user(
        principal.user_id,
        username=username,
        display_name=display_name,
        password=password,
        confirm_password=confirm_password,
        role_code=role_code,
        connection_factory=connection_factory or get_connection,
    )
    require_role(state,'admin')
    return result


def update_admin_user(state,target_user_id,*,display_name,role_code,is_active,connection_factory=None):
    principal=require_role(state,'admin')
    from src.database.user_management import update_user
    result=update_user(
        principal.user_id,
        target_user_id,
        display_name=display_name,
        role_code=role_code,
        is_active=is_active,
        connection_factory=connection_factory or get_connection,
    )
    if not result["is_active"] or result.get("role_changed"):
        REGISTRY.revoke_user(result["user_id"])
    require_role(state,'admin')
    return result


def reset_admin_user_password(state,target_user_id,*,new_password,confirm_password,connection_factory=None):
    principal=require_role(state,'admin')
    from src.database.user_management import reset_user_password
    result=reset_user_password(
        principal.user_id,
        target_user_id,
        new_password=new_password,
        confirm_password=confirm_password,
        connection_factory=connection_factory or get_connection,
    )
    REGISTRY.revoke_user(result["user_id"])
    require_role(state,'admin')
    return result
