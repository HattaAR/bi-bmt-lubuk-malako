"""Upload inputs and session-local workflow, reusing ETL/business services."""
from datetime import date
from dataclasses import replace
import hashlib
import os
from pathlib import Path,PureWindowsPath
import re
import tempfile

from src.etl.active_candidate import (
    prepare_candidate,CandidateValidationError,fingerprint,Finding,
    check_active_row_dates,
)
from src.etl.excel_reader import MAX_UPLOAD_BYTES,check_container,open_book
from src.etl.historical import prepare_historical
from src.etl.validate_active import REFERENCE_FILE,_select_sheet_name

ROOT=Path(__file__).resolve().parents[2]
MONTH_NAMES_ID=(
    'Januari','Februari','Maret','April','Mei','Juni',
    'Juli','Agustus','September','Oktober','November','Desember',
)


class MetadataValidationError(ValueError):
    """Structured Stage 1 / metadata validation errors with 3-part admin messages."""
    def __init__(self,errors):
        self.errors=tuple(errors)
        super().__init__(' '.join(item['message'] for item in self.errors))


class UploadFormatError(ValueError):
    """Sanitized workbook/container validation error with specific admin guidance."""
    def __init__(self,message,*,rule_code='INPUT_INVALID',field_name=None):
        super().__init__(message)
        self.rule_code=rule_code
        self.field_name=field_name


def format_id_date(value):
    return value.strftime('%d/%m/%Y')


def format_id_month_year(month,year):
    return f'{MONTH_NAMES_ID[month-1]} {year}'


def safe_filename(name):
    if not isinstance(name,str) or any(ord(c)<32 for c in name):
        raise UploadFormatError(
            'Nama berkas mengandung karakter yang tidak valid. Sistem hanya menerima nama berkas teks standar untuk keamanan penyimpanan. Ubah nama berkas tanpa karakter kontrol lalu unggah ulang.',
            field_name='filename',
        )
    name=PureWindowsPath(name.replace('/','\\')).name
    if (not name or len(name)>160 or re.search(r'[<>:"|?*]',name)
        or Path(name).suffix.lower() not in ('.xls','.xlsx')
        or name.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}):
        raise UploadFormatError(
            'Format atau nama berkas tidak valid (harus berakhiran .xls atau .xlsx dan maksimal 160 karakter). Sistem hanya membaca berkas Excel standar. Ganti nama atau simpan berkas dalam format .xls/.xlsx lalu unggah ulang.',
            field_name='filename',
        )
    return name


def check_upload(name,contents,*,dataset_kind='active'):
    name=safe_filename(name)
    try:
        check_container(name,contents)
    except ValueError as error:
        raw=str(error)
        if 'maksimal 50 MB' in raw or 'lebih dari nol' in raw:
            raise UploadFormatError(
                'Berkas kosong atau ukurannya melampaui batas maksimal 50 MB. Batas ukuran diterapkan agar pemeriksaan berjalan stabil. Pastikan berkas berisi data dan ukurannya tidak lebih dari 50 MB, lalu unggah ulang.',
                field_name='file',
            ) from None
        if 'konten aktif' in raw or 'tautan eksternal' in raw:
            raise UploadFormatError(
                'Berkas memuat makro, objek tertanam, atau tautan eksternal yang tidak diizinkan. Konten aktif ditolak demi keamanan sistem. Simpan ulang berkas sebagai Excel standar (.xlsx/.xls) tanpa makro atau tautan eksternal.',
                field_name='file',
            ) from None
        raise UploadFormatError(
            f"Isi berkas '{name}' bukan workbook Excel (.xls/.xlsx) yang valid atau formatnya rusak. Berkas tidak dapat dibaca bila hanya diganti ekstensinya tanpa disimpan sebagai Excel. Buka berkas di Excel, simpan ulang sebagai .xlsx/.xls, lalu unggah kembali.",
            field_name='file',
        ) from None
    # Structural validation and formula rejection occur before retaining bytes.
    fallback='first_sheet' if dataset_kind=='historical' else 'single_sheet'
    sheets=[]
    selected=None
    try:
        book=open_book(Path(name),contents)
        try:
            sheets=list(book.sheet_names())
            selected,_used_fallback=_select_sheet_name(sheets,'SQLRESULT',fallback)
            book.sheet_by_name(selected)
        finally:
            if hasattr(book,'release_resources'):book.release_resources()
        if dataset_kind=='active':
            inline_ref=next((s for s in sheets if s.strip().lower()=='sqlresult1' and s!=selected),None)
            if inline_ref:
                ref_book=open_book(Path(name),contents)
                try:
                    ref_book.sheet_by_name(inline_ref)
                finally:
                    if hasattr(ref_book,'release_resources'):ref_book.release_resources()
    except ValueError as error:
        raw=str(error)
        if 'Formula Excel' in raw:
            target_sheet=selected or 'Excel'
            raise UploadFormatError(
                f"Berkas memuat formula Excel pada sheet '{target_sheet}' yang tidak didukung. Nilai formula dapat berubah saat dibuka dan bukan nilai ekspor tetap. Salin lalu tempel sebagai nilai asli (Copy -> Paste Values) di Excel, simpan ulang, dan unggah kembali.",
                field_name='sheet',
            ) from None
        if 'batas sel' in raw:
            raise UploadFormatError(
                'Jumlah sel pada workbook melampaui batas maksimal pemeriksaan sistem. Berkas terlalu besar berpotensi membuat validasi gagal. Hapus baris/kolom kosong berlebih di Excel, simpan ulang, lalu unggah kembali.',
                field_name='sheet',
            ) from None
        if 'lebih dari satu sheet' in raw:
            sheet_list=', '.join(sheets[:6]) + ('...' if len(sheets)>6 else '')
            raise UploadFormatError(
                f"Sheet 'SQLRESULT' tidak ditemukan dan berkas memiliki {len(sheets)} sheet ({sheet_list}). Sistem tidak dapat memilih sheet pembiayaan aktif secara otomatis jika terdapat lebih dari satu sheet tanpa nama 'SQLRESULT'. Sisakan 1 sheet data aktif atau beri nama sheet utamanya 'SQLRESULT', lalu unggah ulang.",
                field_name='sheet',
            ) from None
        if 'tidak memiliki sheet' in raw:
            raise UploadFormatError(
                'Workbook tidak memiliki sheet data sama sekali. Sistem memerlukan minimal 1 sheet berisi tabel data pembiayaan. Pastikan berkas ekspor berisi sheet data lalu unggah ulang.',
                field_name='sheet',
            ) from None
        raise UploadFormatError(
            f"Struktur berkas '{name}' tidak valid atau tidak dapat dibaca. Pastikan berkas adalah ekspor Excel standar tanpa formula atau kerusakan format, lalu unggah ulang.",
            field_name='file',
        ) from None
    except Exception:
        # Workbook parser errors may contain arbitrary source strings/paths.
        raise UploadFormatError(
            f"Berkas '{name}' tidak dapat dibuka sebagai workbook Excel (kemungkinan rusak atau terproteksi kata sandi). Sistem hanya membaca berkas .xls/.xlsx standar tanpa enkripsi. Buka di Excel, simpan ulang tanpa proteksi, lalu unggah kembali.",
            field_name='file',
        ) from None
    return name


def _validate_text_field(value,label,limit,*,field,rule_code,required=True):
    if value is None or (isinstance(value,str) and not value.strip()):
        if not required:
            return '',None
        return None,dict(
            field=field,
            rule_code=rule_code,
            message=f"{label} masih kosong. {label} wajib diisi agar versi data dapat dikenali di Riwayat Unggahan dan dashboard. Silakan isi {label.lower()} (maksimal {limit} karakter).",
        )
    if not isinstance(value,str) or any(ord(c)<32 and c not in '\n\t' for c in value):
        return None,dict(
            field=field,
            rule_code=rule_code,
            message=f"{label} memuat karakter tidak valid. Karakter kontrol tidak diizinkan pada metadata laporan. Perbaiki isian {label.lower()} lalu coba lagi.",
        )
    cleaned=value.strip()
    if len(cleaned)>limit:
        return None,dict(
            field=field,
            rule_code=rule_code,
            message=f"{label} terlalu panjang ({len(cleaned)} karakter; maksimal {limit} karakter). Metadata harus ringkas agar tersimpan sesuai batas skema database. Persingkat isian {label.lower()} lalu coba lagi.",
        )
    return cleaned,None


def validate_stage1_metadata(values,*,dataset_kind='active',today=None):
    """Validate Stage 1 metadata for active or historical upload using current server date."""
    current_day=today if today is not None else date.today()
    errors=[]
    name,err=_validate_text_field(
        values.get('report_name'),'Nama Laporan Pengenal',255,
        field='report_name',rule_code='METADATA_REPORT_NAME_INVALID',required=True,
    )
    if err:errors.append(err)

    if dataset_kind=='historical':
        scope,err=_validate_text_field(
            values.get('scope_description'),'Catatan / Cakupan Laporan',2000,
            field='scope_description',rule_code='METADATA_SCOPE_INVALID',required=False,
        )
        if err:errors.append(err)
        if errors:
            raise MetadataValidationError(errors)
        return dict(report_name=name,scope_description=scope)

    scope,err=_validate_text_field(
        values.get('scope_description'),'Cakupan Laporan',2000,
        field='scope_description',rule_code='METADATA_SCOPE_INVALID',required=True,
    )
    if err:errors.append(err)

    unknown_pos=bool(values.get('position_unknown',True))
    position=None
    if not unknown_pos:
        raw_pos=values.get('position_date')
        if type(raw_pos) is not date or raw_pos.year<1000:
            errors.append(dict(
                field='position_date',
                rule_code='POSITION_DATE_INVALID',
                message="Tanggal Posisi belum dipilih atau di luar rentang tanggal yang valid. Tanggal posisi diperlukan bila opsi 'belum diketahui' tidak dicentang. Pilih Tanggal Posisi yang valid atau centang 'Tanggal posisi belum diketahui'.",
            ))
        elif raw_pos>current_day:
            errors.append(dict(
                field='position_date',
                rule_code='FUTURE_POSITION_DATE',
                message=f"Tanggal Posisi ({format_id_date(raw_pos)}) melebihi tanggal hari ini ({format_id_date(current_day)}). Tanggal posisi harus mencerminkan kondisi portofolio aktual yang sudah terjadi, bukan tanggal masa depan. Ubah Tanggal Posisi maksimal {format_id_date(current_day)} atau centang 'belum diketahui'.",
            ))
        else:
            position=raw_pos

    unknown_exp=bool(values.get('export_unknown',True))
    export_date=None
    export_month=None
    export_year=None
    period=None
    if not unknown_exp:
        raw_export=values.get('export_date')
        raw_month=values.get('export_month')
        raw_year=values.get('export_year')
        export_date_ok=True
        if raw_export is not None:
            if type(raw_export) is not date or raw_export.year<1000:
                export_date_ok=False
                errors.append(dict(
                    field='export_date',
                    rule_code='EXPORT_DATE_INVALID',
                    message='Tanggal lengkap ekspor tidak valid atau berada di luar rentang tahun yang didukung (>= 1000). Perbaiki Tanggal lengkap ekspor atau kosongkan bila tidak diketahui.',
                ))
            elif raw_export>current_day:
                export_date_ok=False
                errors.append(dict(
                    field='export_date',
                    rule_code='FUTURE_EXPORT_DATE',
                    message=f"Tanggal lengkap ekspor ({format_id_date(raw_export)}) melebihi tanggal hari ini ({format_id_date(current_day)}). Berkas tidak mungkin diekspor pada tanggal masa depan. Perbaiki Tanggal lengkap ekspor maksimal {format_id_date(current_day)}.",
                ))
            else:
                export_date=raw_export

        period_ok=True
        if (raw_month is None)!=(raw_year is None):
            period_ok=False
            errors.append(dict(
                field='export_period',
                rule_code='EXPORT_PERIOD_INCOMPLETE',
                message='Pilihan Bulan dan Tahun ekspor harus diisi bersama. Satu komponen saja tidak cukup menentukan periode ekspor. Lengkapi keduanya atau kosongkan bersama jika hanya mengisi Tanggal lengkap.',
            ))
        elif raw_month is not None:
            if (type(raw_month) is not int or type(raw_year) is not int
                    or not 1<=raw_month<=12 or not 1000<=raw_year<=9999):
                period_ok=False
                errors.append(dict(
                    field='export_period',
                    rule_code='EXPORT_PERIOD_INVALID',
                    message='Periode Bulan/Tahun ekspor tidak valid. Pilih bulan Januari–Desember dan tahun 4 digit yang valid.',
                ))
            else:
                export_month,export_year=raw_month,raw_year
                if (export_year,export_month)>(current_day.year,current_day.month):
                    period_ok=False
                    errors.append(dict(
                        field='export_period',
                        rule_code='FUTURE_EXPORT_DATE',
                        message=f"Periode Waktu Ekspor ({format_id_month_year(export_month,export_year)}) melebihi bulan berjalan ({format_id_month_year(current_day.month,current_day.year)}). Waktu ekspor tidak boleh berada di masa depan. Ubah Bulan/Tahun ekspor maksimal {format_id_month_year(current_day.month,current_day.year)}.",
                    ))
                else:
                    period=f'{export_year:04d}-{export_month:02d}'

        if raw_export is not None and export_month is not None and export_year is not None and type(raw_export) is date:
            if (raw_export.year,raw_export.month)!=(export_year,export_month):
                errors.append(dict(
                    field='export_date',
                    rule_code='EXPORT_DATE_MISMATCH',
                    message=f"Tanggal lengkap ekspor ({format_id_date(raw_export)}) tidak sesuai dengan pilihan Bulan/Tahun ekspor ({format_id_month_year(export_month,export_year)}). Kedua isian merujuk ke waktu ekspor yang sama sehingga tidak boleh bertentangan. Samakan pilihan Bulan/Tahun dengan Tanggal lengkap ekspor.",
                ))

        if raw_export is None and raw_month is None and raw_year is None:
            errors.append(dict(
                field='export_period',
                rule_code='EXPORT_PERIOD_MISSING',
                message="Waktu Ekspor belum diisi padahal opsi 'Waktu ekspor belum diketahui' tidak dicentang. Sistem memerlukan kejelasan waktu ekspor atau status belum diketahui. Isi Bulan & Tahun / Tanggal lengkap ekspor, atau centang 'Waktu ekspor belum diketahui'.",
            ))

        if position is not None and export_date_ok and period_ok:
            if export_date is not None and position>export_date:
                errors.append(dict(
                    field='position_date',
                    rule_code='POSITION_AFTER_EXPORT',
                    message=f"Tanggal Posisi ({format_id_date(position)}) lebih maju daripada Waktu Ekspor ({format_id_date(export_date)}). Kondisi saldo pada berkas tidak mungkin lebih baru daripada tanggal saat berkas diekspor dari aplikasi BMT. Periksa dan perbaiki Tanggal Posisi atau Waktu Ekspor.",
                ))
            elif export_date is None and export_month is not None and export_year is not None and (position.year,position.month)>(export_year,export_month):
                errors.append(dict(
                    field='position_date',
                    rule_code='POSITION_AFTER_EXPORT',
                    message=f"Tanggal Posisi ({format_id_date(position)}) lebih maju daripada periode Waktu Ekspor ({format_id_month_year(export_month,export_year)}). Kondisi saldo pada berkas tidak mungkin lebih baru daripada bulan ekspor berkas. Perbaiki Tanggal Posisi atau Bulan/Tahun ekspor.",
                ))

    if errors:
        raise MetadataValidationError(errors)

    return dict(
        report_name=name,
        scope_description=scope,
        position_date=position.isoformat() if position else None,
        position_date_status='unknown' if unknown_pos else 'confirmed',
        export_date=export_date.isoformat() if export_date else None,
        export_period_text=period,
    )


def normalize_metadata(values,*,today=None):
    return validate_stage1_metadata(values,dataset_kind='active',today=today)


def attach_metadata(candidate,metadata,*,today=None):
    """Canonical validated metadata participates in active identity; dictionary stays reusable."""
    # Revalidate persisted JSON, not just browser input.
    month=year=None
    if metadata.get('export_period_text'):
        year,month=map(int,metadata['export_period_text'].split('-'))
    checked=normalize_metadata(dict(report_name=metadata.get('report_name'),scope_description=metadata.get('scope_description'),
        position_unknown=metadata.get('position_date_status')=='unknown',
        position_date=date.fromisoformat(metadata['position_date']) if metadata.get('position_date') else None,
        export_unknown=not (metadata.get('export_date') or metadata.get('export_period_text')),
        export_date=date.fromisoformat(metadata['export_date']) if metadata.get('export_date') else None,
        export_month=month,export_year=year),today=today)
    if checked!=metadata:raise ValueError('Metadata laporan tidak konsisten.')
    if candidate.report_metadata:
        if candidate.report_metadata!=metadata:raise ValueError('Metadata kandidat telah ditetapkan; validasi ulang sumber.')
        return candidate
    pos_date=date.fromisoformat(metadata['position_date']) if metadata['position_date'] else None
    findings=[f for f in candidate.findings if not (f.rule_code=='POSITION_DATE_UNKNOWN' and metadata['position_date'])]
    if pos_date is not None:
        date_blockers=check_active_row_dates(candidate.rows,today=None,position_date=pos_date)
        if date_blockers:
            raise CandidateValidationError(
                'Tanggal realisasi pada berkas melebihi Tanggal Posisi laporan.',
                [*date_blockers,*findings],
                column_mapping=candidate.column_mapping,
            )
    return replace(candidate,ingestion_key=fingerprint({'source_identity':candidate.ingestion_key,'report_metadata':metadata}),
                   report_metadata=metadata,position_date=pos_date,findings=findings)


def input_key(name,contents,values):
    return fingerprint(dict(filename=name,sha256=hashlib.sha256(contents).hexdigest(),metadata=values))


def normalize_historical_metadata(values,*,today=None):
    return validate_stage1_metadata(values,dataset_kind='historical',today=today)


def sync_inputs(state,key):
    flow=state.get('admin_workflow')
    if not flow or flow.get('input_key')!=key:
        state['admin_workflow']=dict(input_key=key,stage=1)
        state['admin_warning_ack']=False;state['admin_publish_ack']=False
        state['admin_identical_ack']=False;state['admin_publish_identical_ack']=False
    return state['admin_workflow']


def stage_file(name,contents,*,storage_root=None):
    name=safe_filename(name);root=Path(storage_root or os.getenv('BI_BMT_UPLOAD_DIR',ROOT/'data/uploads')).resolve()
    target=root/hashlib.sha256(contents).hexdigest()/name
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.resolve().is_relative_to(root):raise ValueError('Lokasi unggah tidak valid.')
    try:
        with target.open('xb') as stream:stream.write(contents)
    except FileExistsError:
        if target.read_bytes()!=contents:raise ValueError('Berkas tersimpan tidak cocok dengan hash.')
    return target


def _has_reference_sheet(path):
    try:
        book=open_book(path)
        try:
            sheets=list(book.sheet_names())
        finally:
            if hasattr(book,'release_resources'):book.release_resources()
        return any(s.strip().lower()=='sqlresult1' for s in sheets)
    except Exception:
        return False


def _resolve_reference_file(reference_path,*,storage_root=None):
    if reference_path is False:
        return None
    env_ref=os.getenv('BI_BMT_REFERENCE_FILE')
    candidate_path=reference_path if reference_path is not None else (env_ref if env_ref is not None else REFERENCE_FILE)
    if not candidate_path:
        return None
    ref_path=Path(candidate_path)
    if not ref_path.is_file() or not _has_reference_sheet(ref_path):
        return None
    return stage_file(ref_path.name,ref_path.read_bytes(),storage_root=storage_root)


def prepare_upload(name,contents,metadata,*,reference_path=None,storage_root=None,connection_factory=None,today=None,stage=True):
    name=check_upload(name,contents,dataset_kind='active')
    if not stage:
        with tempfile.TemporaryDirectory(prefix='bmt-validate-') as tmpdir:
            tmp_root=Path(tmpdir)
            active=tmp_root/name
            active.write_bytes(contents)
            staged_ref=_resolve_reference_file(reference_path,storage_root=tmp_root)
            fallback_ref=None
            if staged_ref is None and connection_factory is not None:
                from src.database.upload_duplicates import load_db_reference_fallback
                fallback_ref=load_db_reference_fallback(connection_factory=connection_factory)
            candidate=prepare_candidate(
                active,
                staged_ref,
                allow_sheet_fallback=True,
                fallback_reference=fallback_ref,
                allow_missing_reference=True,
                today=today,
            )
            return attach_metadata(candidate,metadata,today=today)
    active=stage_file(name,contents,storage_root=storage_root)
    # Snapshot trusted configured dictionary if available; otherwise fall back to
    # inline SQLRESULT1, saved DB dictionary, or raw-code fallback.
    staged_ref=_resolve_reference_file(reference_path,storage_root=storage_root)
    fallback_ref=None
    if staged_ref is None and connection_factory is not None:
        from src.database.upload_duplicates import load_db_reference_fallback
        fallback_ref=load_db_reference_fallback(connection_factory=connection_factory)
    candidate=prepare_candidate(
        active,
        staged_ref,
        allow_sheet_fallback=True,
        fallback_reference=fallback_ref,
        allow_missing_reference=True,
        today=today,
    )
    return attach_metadata(candidate,metadata,today=today)


def prepare_historical_upload(name,contents,metadata,*,storage_root=None,today=None,stage=True):
    checked_meta=normalize_historical_metadata(metadata,today=today)
    name=check_upload(name,contents,dataset_kind='historical')
    if not stage:
        with tempfile.TemporaryDirectory(prefix='bmt-validate-') as tmpdir:
            staged=Path(tmpdir)/name
            staged.write_bytes(contents)
            candidate=prepare_historical(staged,allow_sheet_fallback=True)
            return replace(candidate,report_metadata=checked_meta)
    staged=stage_file(name,contents,storage_root=storage_root)
    candidate=prepare_historical(staged,allow_sheet_fallback=True)
    return replace(candidate,report_metadata=checked_meta)


def materialize_candidate_sources(flow):
    """Persist validated raw upload bytes to immutable storage only when loading a candidate."""
    if flow.get('materialized',True):
        return flow['candidate']
    pending=flow.get('_pending_stage')
    if not pending:
        raise ValueError('Berkas unggahan tidak tersedia; lakukan pemeriksaan ulang.')
    contents=pending['contents']
    name=pending['name']
    storage_root=pending.get('storage_root')
    candidate=flow['candidate']
    if flow.get('dataset_kind')=='historical':
        if hashlib.sha256(contents).hexdigest()!=candidate.source.sha256:
            raise ValueError('Sumber berubah setelah validasi.')
        staged=stage_file(name,contents,storage_root=storage_root)
        candidate=replace(candidate,source=replace(candidate.source,path=staged))
    else:
        if hashlib.sha256(contents).hexdigest()!=candidate.active_source.sha256:
            raise CandidateValidationError('Sumber berubah setelah validasi; jalankan ulang persiapan.')
        staged_active=stage_file(name,contents,storage_root=storage_root)
        new_active=replace(candidate.active_source,path=staged_active)
        new_ref=candidate.reference_source
        if candidate.reference_mode=='file':
            if candidate.reference_source.sha256==candidate.active_source.sha256:
                new_ref=replace(candidate.reference_source,path=staged_active)
            else:
                staged_ref=_resolve_reference_file(pending.get('reference_path'),storage_root=storage_root)
                if staged_ref is None or hashlib.sha256(staged_ref.read_bytes()).hexdigest()!=candidate.reference_source.sha256:
                    raise CandidateValidationError('Kamus referensi berubah setelah validasi; jalankan ulang persiapan.')
                new_ref=replace(candidate.reference_source,path=staged_ref)
        candidate=replace(candidate,active_source=new_active,reference_source=new_ref)
    flow['candidate']=candidate
    flow['materialized']=True
    flow.pop('_pending_stage',None)
    return candidate
