"""Admin-only operations; fresh guards and identity derived from session, never UI."""
from dataclasses import replace
from src.auth.session import require_role
from src.database.connection import get_connection
from src.services.admin_upload import (
    prepare_upload,prepare_historical_upload,normalize_metadata,normalize_historical_metadata,
    sync_inputs,input_key,
)
from src.etl.active_candidate import CandidateValidationError,Finding
from src.etl.historical import build_historical_findings,make_admin_identical_rows_decision


def validate_upload(state,name,contents,values,*,dataset_kind='active',**options):
    require_role(state,'admin')
    if dataset_kind not in ('active','historical'):
        raise ValueError('Jenis dataset unggahan tidak didukung.')
    fingerprint_values={k:str(v) if v is not None else None for k,v in values.items()}
    fingerprint_values['_dataset_kind']=dataset_kind
    key=input_key(name,contents,fingerprint_values)
    # Input fingerprint includes even invalid metadata so old results cannot survive.
    flow=sync_inputs(state,key)
    flow.clear();flow.update(input_key=key,dataset_kind=dataset_kind,stage=2)
    if dataset_kind=='historical':
        try:
            metadata=normalize_historical_metadata(values)
            candidate=prepare_historical_upload(name,contents,metadata,**options)
            findings=build_historical_findings(candidate)
            has_blocking=any(f.severity=='blocking' for f in findings)
        except (ValueError,OSError):
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,
                'Berkas historis atau metadata tidak valid. Pastikan sheet SQLRESULT memuat kolom tgl_realisasi, tgl_jatuh_tempo, tgl_akhir_trans, dan jml_pinjaman tanpa formula.','historical_analysis')])
        else:
            flow.update(valid=not has_blocking,candidate=candidate,findings=findings)
    else:
        try:
            metadata=normalize_metadata(values)
            candidate=prepare_upload(name,contents,metadata,**options)
        except CandidateValidationError as error:
            flow.update(valid=False,findings=list(error.findings) or [Finding('INPUT_INVALID','blocking',None,None,None,'Struktur/nilai sumber tidak valid.','etl_active')])
        except (ValueError,OSError):
            flow.update(valid=False,findings=[Finding('INPUT_INVALID','blocking',None,None,None,
                'Berkas, sheet, metadata, atau kamus tidak dapat divalidasi. Periksa format, kolom wajib dan isian laporan.','etl_active')])
        else:
            flow.update(valid=True,candidate=candidate,findings=candidate.findings)
    require_role(state,'admin')
    return flow


def _validated(state):
    flow=state.get('admin_workflow',{})
    if not flow.get('valid') or 'candidate' not in flow:raise ValueError('Lakukan pemeriksaan valid sebelum melanjutkan.')
    if flow.get('dataset_kind')=='historical':
        flow['candidate'].verify_source()
    else:
        flow['candidate'].verify_sources()
    return flow


def load_upload(state,*,warnings_acknowledged=False,identical_rows_confirmed=False,identical_rows_note=None,connection_factory=None):
    principal=require_role(state,'admin');flow=_validated(state)
    if any(f.severity=='warning' for f in flow['findings']) and not warnings_acknowledged:
        raise ValueError('Tinjau dan akui batas penggunaan warning sebelum memuat kandidat.')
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
            flow['findings']=build_historical_findings(candidate)
        from src.database.historical import load_historical
        result=load_historical(candidate,admin_id=principal.user_id,
                               connection_factory=connection_factory or get_connection)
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
    require_role(state,'admin')
    return result
