"""Historical SQLRESULT extraction/validation. Never joins active contracts."""
from collections import defaultdict
from dataclasses import dataclass,field
from datetime import date
from decimal import Decimal
import hashlib
from pathlib import Path
from src.etl.active_candidate import Finding,Source,fingerprint
from src.etl.validate_active import (
    HISTORICAL_OPTIONAL_SPECS,HISTORICAL_REQUIRED_COLUMNS,
    build_column_mapping,read_xls,date_value,money_value,
)

VERSION='historical-v3-bmt-confirmed'
READABLE_VERSIONS={'historical-v1','historical-v2-audit',VERSION}
# Business evidence supplied by the user on behalf of BMT, 3 November 2026.
# Scoped to audited bytes/sheet, never a blanket deduplication override.
IDENTICAL_ROWS_DECISIONS={
    ('ddcf0647dc2cead8a19c2878d2bcea9149ee2fc86d6cc3b288d16c364333df28','SQLRESULT'):
        dict(decision_id='BMT-HIST-2026-11-03-KEEP-ALL',confirmed_on='2026-11-03',
             interpretation='distinct_financings_equal_values',retain_all_records=True,
             evidence='Konfirmasi BMT disampaikan pengguna: nilai identik merupakan pembiayaan berbeda.')
}
DEFAULT_FILE=Path(__file__).resolve().parents[2]/'data/raw/historis/SQLRESULT.XLS'
DATE_FIELDS=('tgl_realisasi','tgl_jatuh_tempo','tgl_akhir_trans')


def identical_rows_decision(source_identity):
    if not source_identity:return None
    decision=IDENTICAL_ROWS_DECISIONS.get((source_identity['sha256'],source_identity['sheet']))
    return dict(decision) if decision else None


def make_admin_identical_rows_decision(source_identity,*,admin_id,admin_name=None,confirmed_on=None,evidence=None):
    if not source_identity or not source_identity.get('sha256') or not source_identity.get('sheet'):
        raise ValueError('Identitas berkas historis tidak lengkap untuk konfirmasi baris identik.')
    if isinstance(admin_id,bool) or not isinstance(admin_id,int) or admin_id<=0:
        raise ValueError('ID admin wajib valid untuk konfirmasi baris identik.')
    confirmed=confirmed_on or date.today().isoformat()
    date.fromisoformat(confirmed)
    clean_evidence=(evidence.strip() if isinstance(evidence,str) else '')
    if len(clean_evidence)>500:
        raise ValueError('Catatan konfirmasi baris identik maksimal 500 karakter.')
    if not clean_evidence:
        clean_evidence='Konfirmasi eksplisit admin melalui UI: baris identik telah dikonfirmasi BMT sebagai catatan pembiayaan terpisah.'
    return dict(
        decision_id=f"ADMIN-UI-KEEP-ALL-{source_identity['sha256'][:12]}",
        source_type='admin_ui_confirmation',
        confirmed_by=admin_id,
        confirmed_by_name=admin_name,
        confirmed_on=confirmed,
        interpretation='distinct_financings_equal_values',
        retain_all_records=True,
        evidence=clean_evidence,
    )


def is_valid_admin_identical_rows_decision(decision,source_identity):
    if not isinstance(decision,dict) or not isinstance(source_identity,dict):
        return False
    sha=source_identity.get('sha256')
    if not isinstance(sha,str) or len(sha)<12:
        return False
    confirmed_by=decision.get('confirmed_by')
    confirmed_on=decision.get('confirmed_on')
    evidence=decision.get('evidence')
    if (decision.get('source_type')!='admin_ui_confirmation'
            or decision.get('retain_all_records') is not True
            or decision.get('interpretation')!='distinct_financings_equal_values'
            or decision.get('decision_id')!=f'ADMIN-UI-KEEP-ALL-{sha[:12]}'
            or isinstance(confirmed_by,bool) or not isinstance(confirmed_by,int) or confirmed_by<=0
            or not isinstance(evidence,str) or not evidence.strip() or len(evidence)>500
            or not isinstance(confirmed_on,str)):
        return False
    try:
        date.fromisoformat(confirmed_on)
    except ValueError:
        return False
    return True


def summarize(rows):
    n=len(rows);eligible=sum(bool(r['eligible']) for r in rows)
    late=sum(r['target_late']==1 for r in rows)
    return dict(rows=n,eligible=eligible,late=late,
                original_principal=sum((r['original_principal'] or Decimal(0) for r in rows),Decimal(0)),
                invalid_nominal=sum(r['original_principal'] is None for r in rows))


def comparison_summary(rows):
    result=summarize(rows);n=result['eligible'];late=result['late']
    return dict(result,on_time=n-late,excluded_dates=result['rows']-n,
                on_time_percent=Decimal(n-late)*100/n if n else None,
                late_percent=Decimal(late)*100/n if n else None)


def _hist_sort_key(item):
    return tuple("" if v is None else ("1:" + ",".join(v) if isinstance(v, list) else "1:" + str(v)) for v in item)


def historical_content_digest(rows):
    """Canonical SHA-256 of analytic historical rows, independent of filename/sheet/order/non-analytic cols."""
    values=[]
    for row in rows:
        real=row['realization_date']
        mat=row['original_maturity_date']
        comp=row['completion_date']
        principal=row['original_principal']
        issues=sorted(row['date_issues']) if row.get('date_issues') else []
        values.append([
            real.isoformat() if hasattr(real,'isoformat') else real,
            mat.isoformat() if hasattr(mat,'isoformat') else mat,
            comp.isoformat() if hasattr(comp,'isoformat') else comp,
            format(Decimal(principal),'.2f') if principal is not None else None,
            issues,
        ])
    values.sort(key=_hist_sort_key)
    return fingerprint(values)


def historical_digest(rows):
    """Canonical parsed facts AND full raw lineage, independent of MySQL types."""
    values=[]
    for row in sorted(rows,key=lambda r:r['source_row_number']):
        item={k:row[k] for k in ('source_row_number','realization_date','original_maturity_date',
            'completion_date','contract_duration_days','target_late','completion_delay_days','date_issues','raw_values')}
        item['eligible']=int(row['eligible'])
        for key in ('realization_date','original_maturity_date','completion_date'):
            item[key]=item[key].isoformat() if item[key] is not None else None
        principal=row['original_principal']
        item['original_principal']=format(principal,'.2f') if principal is not None else None
        values.append(item)
    return fingerprint(values)


def classify_dates(realization,maturity,completion):
    issues=[]
    if any(d is None for d in (realization,maturity,completion)):issues.append('missing_or_invalid_date')
    duration=(maturity-realization).days if realization and maturity and maturity>=realization else None
    if realization and maturity and maturity<realization:issues.append('maturity_before_realization')
    if realization and completion and completion<realization:issues.append('completion_before_realization')
    valid=not issues
    return dict(realization_date=realization,original_maturity_date=maturity,completion_date=completion,
                contract_duration_days=duration,eligible=valid,target_late=int(completion>maturity) if valid else None,
                completion_delay_days=max(0,(completion-maturity).days) if valid else None,date_issues=issues)


@dataclass
class HistoricalCandidate:
    source:Source
    rows:list=field(repr=False)
    report_metadata:dict|None=None
    admin_identical_decision:dict|None=None
    column_mapping:dict|None=None
    sheet_fallback:bool=False
    missing_optional_columns:tuple=()
    content_sha256:str=''

    @property
    def key(self):
        payload={'source':self.source.identity(),'rules':VERSION}
        if self.report_metadata:
            payload['report_metadata']=self.report_metadata
        if self.admin_identical_decision:
            payload['admin_identical_decision_id']=self.admin_identical_decision.get('decision_id')
            payload['admin_identical_confirmed_by']=self.admin_identical_decision.get('confirmed_by')
        return fingerprint(payload)

    @property
    def summary(self):
        return summarize(self.rows)

    @property
    def audit(self):
        # All imported columns, cell types and values participate; never dedup
        # by just dates/nominal. Empty raw fixtures cannot prove equality.
        groups=defaultdict(list);distinct=[]
        available=all(bool(r['raw_values']) for r in self.rows)
        for row in self.rows:
            key=fingerprint(row['raw_values']) if available else str(row['source_row_number'])
            if not groups[key]:distinct.append(row)
            groups[key].append(row['source_row_number'])
        duplicates=[g for g in groups.values() if len(g)>1]
        decision=identical_rows_decision(self.source.identity()) if self.source else None
        if decision is None and self.admin_identical_decision is not None and duplicates:
            decision=dict(self.admin_identical_decision)
        return dict(grain='source_record_per_dataset_version',unique_contracts=None,
                    exact_row_check_available=available,
                    source_columns=list(self.rows[0]['raw_values']) if self.rows else [],
                    duplicate_groups=duplicates,duplicate_group_count=len(duplicates),
                    duplicate_extra_records=sum(len(g)-1 for g in duplicates),
                    identical_records=sum(len(g) for g in duplicates),
                    all_records=comparison_summary(self.rows),
                    sensitivity_distinct_rows=comparison_summary(distinct) if available else None,
                    identical_rows_decision=decision,
                    publication_decision=('confirmed_distinct_records_keep_all' if decision else
                        'awaiting_bmt_identical_rows' if duplicates else 'no_identical_rows_detected'))

    def verify_source(self):
        if hashlib.sha256(self.source.path.read_bytes()).hexdigest()!=self.source.sha256:raise ValueError('Sumber berubah setelah validasi.')


def _fmt_d(value):
    return value.strftime('%d/%m/%Y') if value is not None else 'kosong'


def _sample_hist_rows(items,limit=5):
    sample=', '.join(f"Baris {row_no} ({_fmt_d(val)})" for row_no,val in items[:limit])
    if len(items)>limit:
        sample+=f", dan {len(items)-limit} baris lainnya"
    return sample


def check_historical_row_dates(rows,*,today=None):
    """Validate row-level dates for historical finished financings against server date."""
    current_day=today if today is not None else date.today()
    findings=[]
    future_real=[
        (r['source_row_number'],r['realization_date'])
        for r in rows
        if r['realization_date'] is not None and r['realization_date']>current_day
    ]
    if future_real:
        findings.append(Finding(
            'HISTORICAL_FUTURE_REALIZATION_DATE',
            'blocking',
            None,
            future_real[0][0],
            'tgl_realisasi',
            f"Ditemukan {len(future_real)} baris historis dengan tgl_realisasi melebihi hari ini ({_fmt_d(current_day)}), contoh: {_sample_hist_rows(future_real)}. Data pembiayaan selesai tidak mungkin terealisasi di masa depan. Periksa salah ketik tahun atau format tanggal pada kolom tgl_realisasi di berkas sumber, lalu unggah ulang.",
            'historical_analysis',
        ))
    future_comp=[
        (r['source_row_number'],r['completion_date'])
        for r in rows
        if r['completion_date'] is not None and r['completion_date']>current_day
    ]
    if future_comp:
        findings.append(Finding(
            'HISTORICAL_FUTURE_COMPLETION_DATE',
            'blocking',
            None,
            future_comp[0][0],
            'tgl_akhir_trans',
            f"Ditemukan {len(future_comp)} baris historis dengan tgl_akhir_trans (tanggal selesai) melebihi hari ini ({_fmt_d(current_day)}), contoh: {_sample_hist_rows(future_comp)}. Pembiayaan yang sudah selesai tidak mungkin memiliki tanggal pelunasan di masa depan. Periksa salah ketik tahun atau format tanggal pada kolom tgl_akhir_trans di berkas sumber, lalu unggah ulang.",
            'historical_analysis',
        ))
    early_payoff=[
        (r['source_row_number'],r['original_maturity_date'],r['completion_date'])
        for r in rows
        if (r['eligible']
            and r['original_maturity_date'] is not None
            and r['completion_date'] is not None
            and r['original_maturity_date']>current_day
            and r['completion_date']<=current_day)
    ]
    if early_payoff:
        sample=', '.join(
            f"Baris {row_no} (jatuh tempo {_fmt_d(mat)}, selesai {_fmt_d(comp)})"
            for row_no,mat,comp in early_payoff[:5]
        )
        if len(early_payoff)>5:
            sample+=f", dan {len(early_payoff)-5} baris lainnya"
        findings.append(Finding(
            'HISTORICAL_EARLY_PAYOFF_FUTURE_MATURITY',
            'information',
            None,
            early_payoff[0][0],
            'tgl_jatuh_tempo',
            f"Terdapat {len(early_payoff)} catatan pelunasan dipercepat dengan tgl_jatuh_tempo di masa depan namun tgl_akhir_trans sudah selesai pada/sebelum {_fmt_d(current_day)}, contoh: {sample}. Kondisi ini sah karena akad lunas lebih cepat dari jadwal, tidak diblokir, dan dihitung tepat waktu.",
            'historical_analysis',
        ))
    return findings


def build_historical_findings(candidate,*,today=None):
    """Produce structured findings consistent with active upload UI rendering."""
    summary=candidate.summary
    audit=candidate.audit
    findings=[]
    if getattr(candidate,'sheet_fallback',False):
        sheet_label=candidate.source.sheet if candidate.source else 'sheet pertama'
        findings.append(Finding('HISTORICAL_SHEET_FALLBACK','information',None,None,None,
            f"Sheet 'SQLRESULT' tidak ditemukan; menggunakan sheet pertama '{sheet_label}' karena seluruh 3 kolom wajib historis tersedia. Tidak ada tindakan yang wajib dilakukan jika sheet tersebut memang berisi data pembiayaan selesai.",
            'historical_analysis'))
    missing_opt_cols={col for col,_ in getattr(candidate,'missing_optional_columns',())}
    for col,note in getattr(candidate,'missing_optional_columns',()):
        findings.append(Finding('OPTIONAL_COLUMN_MISSING','warning',None,None,col,note,'historical_analysis'))
    if summary['rows']==0:
        findings.append(Finding('HISTORICAL_EMPTY_ROWS','blocking',None,None,None,
            'Sheet historis tidak memuat baris data pembiayaan selesai. Sistem memerlukan minimal 1 catatan historis untuk diproses. Pastikan berkas ekspor berisi data lalu unggah ulang.','historical_analysis'))
        return findings
    if summary['eligible']==0:
        findings.append(Finding('HISTORICAL_NO_ELIGIBLE_DATES','blocking',None,None,None,
            'Seluruh baris tidak memiliki urutan tanggal valid (tgl_realisasi <= tgl_jatuh_tempo dan tgl_realisasi <= tgl_akhir_trans). Evaluasi keterlambatan tidak dapat dihitung tanpa catatan layak. Periksa format dan urutan tanggal pada berkas sumber lalu unggah ulang.','historical_analysis'))
    findings.extend(check_historical_row_dates(candidate.rows,today=today))
    identical={line for group in audit['duplicate_groups'] for line in group}
    identical_rule=('historical_identical_values_distinct_records' if audit['identical_rows_decision'] else 'historical_potential_exact_duplicate')
    identical_message=(
        'Catatan audit: baris identik telah dikonfirmasi BMT sebagai pembiayaan berbeda; seluruh record dipertahankan tanpa penghapusan otomatis.'
        if audit['identical_rows_decision']
        else 'Ditemukan baris dengan seluruh nilai kolom identik. Karena data historis tidak memiliki nomor rekening unik, baris tidak dihapus otomatis. Konfirmasikan dengan BMT lalu centang kotak konfirmasi baris identik sebelum menerbitkan.'
    )
    for row in candidate.rows:
        line=row['source_row_number']
        for issue in row['date_issues']:
            if issue=='maturity_before_realization':
                msg=(
                    f"Baris Excel {line} memiliki tgl_jatuh_tempo ({_fmt_d(row['original_maturity_date'])}) lebih awal daripada tgl_realisasi ({_fmt_d(row['realization_date'])}). "
                    "Catatan disimpan pada lineage namun dikecualikan otomatis dari perhitungan durasi dan rasio keterlambatan. "
                    "Tinjau atau perbaiki tanggal di sumber BMT bila diperlukan."
                )
            elif issue=='completion_before_realization':
                msg=(
                    f"Baris Excel {line} memiliki tgl_akhir_trans ({_fmt_d(row['completion_date'])}) lebih awal daripada tgl_realisasi ({_fmt_d(row['realization_date'])}). "
                    "Catatan disimpan pada lineage namun dikecualikan otomatis dari perhitungan durasi dan rasio keterlambatan. "
                    "Tinjau atau perbaiki tanggal di sumber BMT bila diperlukan."
                )
            else:
                msg=(
                    f"Baris Excel {line} memiliki tgl_realisasi ({_fmt_d(row['realization_date'])}), tgl_jatuh_tempo ({_fmt_d(row['original_maturity_date'])}), atau tgl_akhir_trans ({_fmt_d(row['completion_date'])}) yang kosong/tidak valid. "
                    "Catatan disimpan pada lineage namun dikecualikan otomatis dari analisis keterlambatan. "
                    "Tinjau kelengkapan tanggal di sumber BMT bila diperlukan."
                )
            findings.append(Finding('historical_'+issue,'warning',None,line,'tanggal',msg,'historical_analysis'))
        if row['original_principal'] is None and 'jml_pinjaman' not in missing_opt_cols:
            findings.append(Finding('historical_invalid_nominal','warning',None,line,'jml_pinjaman',
                f"Baris Excel {line} memiliki jml_pinjaman kosong, negatif, atau tidak valid. Nilai disimpan NULL sehingga catatan tidak masuk filter Kelompok Nominal. Perbaiki nominal di sumber bila ingin ikut terkelompok.",'historical_analysis'))
        if line in identical:
            findings.append(Finding(identical_rule,'warning',None,line,None,identical_message,'historical_analysis'))
    return findings


def prepare_historical(path=DEFAULT_FILE,*,sheet='SQLRESULT',allow_sheet_fallback=False):
    path=Path(path);content=path.read_bytes()
    result=read_xls(
        path,sheet,HISTORICAL_REQUIRED_COLUMNS,verbose=False,file_contents=content,
        fallback_mode='first_sheet' if allow_sheet_fallback else None,
        dataset_kind='historical',return_meta=True,
    )
    if len(result)==3:
        book,records,meta=result
    else:
        book,records=result
        keys=list(records[0][1].keys()) if records else []
        header_map={k:k for k in keys}
        raw_pairs=[(k,k) for k in keys]
        meta=dict(
            sheet_name=sheet,sheet_fallback=False,available_sheets=[sheet],
            header_map=header_map,raw_headers=raw_pairs,
            column_mapping=build_column_mapping(header_map,raw_pairs,dataset_kind='historical'),
        )
    source=Source(path.resolve(),meta['sheet_name'],hashlib.sha256(content).hexdigest(),len(content))
    present_headers=set(meta['header_map'])
    missing_optional=tuple((col,note) for col,_,note in HISTORICAL_OPTIONAL_SPECS if col not in present_headers)
    has_principal='jml_pinjaman' in present_headers
    rows=[]
    for line,record in records:
        dates=[]
        for name in DATE_FIELDS:
            try:dates.append(date_value(record[name],book.datemode))
            except (ValueError,OverflowError,TypeError):dates.append(None)
        if has_principal:
            try:
                principal=money_value(record['jml_pinjaman'])
                if principal>Decimal('9999999999999999.99'):raise ValueError('Nominal di luar DECIMAL(18,2).')
            except (ValueError,ArithmeticError):principal=None
        else:
            principal=None
        row=classify_dates(*dates)
        row.update(source_row_number=line,original_principal=principal,
                   raw_values={k:{'value':cell.value,'cell_type':cell.ctype} for k,cell in record.items()})
        rows.append(row)
    candidate=HistoricalCandidate(
        source,rows,
        column_mapping=meta['column_mapping'],
        sheet_fallback=bool(meta['sheet_fallback']),
        missing_optional_columns=missing_optional,
        content_sha256=historical_content_digest(rows),
    )
    candidate.verify_source()
    return candidate
