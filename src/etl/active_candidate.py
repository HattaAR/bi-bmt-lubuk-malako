"""Prepare an active candidate without database writes or model execution."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re

import xlrd

from src.etl.validate_active import (
    ACTIVE_COLUMNS, ACTIVE_FILE, ACTIVE_OPTIONAL_SPECS, MONEY_COLUMNS,
    REFERENCE_COLUMNS, REFERENCE_FILE, build_column_mapping,
    date_value, money_value, read_xls, text_value,
)


SCHEMA_VERSION = "active-schema-v1"
MAPPING_VERSION = "active-v1"
VALIDATION_VERSION = "active-validation-v1"
SOURCE_SYSTEM = "BMT"


def fingerprint(value):
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def _fmt_decimal(value, places):
    if value is None:
        return None
    return format(Decimal(value), f".{places}f")


def active_content_digest(rows, *, include_installment=True):
    """Canonical SHA-256 of analytic active rows, independent of filename/sheet/row order."""
    canonical = []
    for row in sorted(rows, key=lambda r: r.account_number):
        item = [
            row.account_number,
            row.marketing_code,
            row.sector_code,
            row.category,
            row.recorded_category,
            _fmt_decimal(row.money["jml_pinjaman"], 2),
            _fmt_decimal(row.money["saldo_nominatif"], 2),
            _fmt_decimal(row.money["tunggakan_pokok"], 2),
            row.realization_date.isoformat() if row.realization_date is not None else None,
            row.maturity_date.isoformat() if row.maturity_date is not None else None,
            _fmt_decimal(row.optional.get("remaining_margin"), 2),
            _fmt_decimal(row.optional.get("recorded_margin"), 6),
            _fmt_decimal(row.optional.get("recorded_tenor"), 2),
            row.optional.get("installment_unit_code"),
            row.optional.get("contract_type_code"),
            row.optional.get("financing_type_code"),
            row.optional.get("financing_subtype_code"),
        ]
        if include_installment:
            item.append(_fmt_decimal(row.source_installment_principal, 2))
        canonical.append(item)
    return fingerprint(canonical)


def active_content_digest_from_db_rows(db_rows, *, include_installment=True):
    """Same canonical SHA-256 computed from fact_pembiayaan_aktif rows joined with dimensions."""
    canonical = []
    for row in sorted(db_rows, key=lambda r: r["account_number"]):
        realization = row.get("realization_date")
        maturity = row.get("maturity_date")
        item = [
            row["account_number"],
            row.get("recorded_marketing_code"),
            row.get("recorded_sector_code"),
            row["collectibility_code"],
            row.get("recorded_collectibility_code"),
            _fmt_decimal(row["original_principal"], 2),
            _fmt_decimal(row["outstanding_principal"], 2),
            _fmt_decimal(row["overdue_principal"], 2),
            realization.isoformat() if hasattr(realization, "isoformat") else realization,
            maturity.isoformat() if hasattr(maturity, "isoformat") else maturity,
            _fmt_decimal(row.get("remaining_margin"), 2),
            _fmt_decimal(row.get("recorded_margin"), 6),
            _fmt_decimal(row.get("recorded_tenor"), 2),
            row.get("installment_unit_code"),
            row.get("contract_type_code"),
            row.get("financing_type_code"),
            row.get("financing_subtype_code"),
        ]
        if include_installment:
            item.append(_fmt_decimal(row.get("source_installment_principal"), 2))
        canonical.append(item)
    return fingerprint(canonical)


class CandidateValidationError(ValueError):
    def __init__(self, message, findings=(), *, column_mapping=None):
        super().__init__(message)
        self.findings = tuple(findings)
        self.column_mapping = column_mapping


def _sample_date_rows(items, limit=5):
    sample = ", ".join(f"Baris {row_no} ({val.strftime('%d/%m/%Y')})" for row_no, val in items[:limit])
    if len(items) > limit:
        sample += f", dan {len(items) - limit} baris lainnya"
    return sample


def check_active_row_dates(rows, *, today=None, position_date=None):
    """Return blocking findings if active realization dates exceed today or confirmed position date."""
    blockers = []
    if today is not None:
        future_real = [
            (r.source_row_number, r.realization_date)
            for r in rows
            if r.realization_date is not None and r.realization_date > today
        ]
        if future_real:
            blockers.append(Finding(
                "ACTIVE_FUTURE_REALIZATION_DATE",
                "blocking",
                "active",
                future_real[0][0],
                "tgl_realisasi",
                f"Ditemukan {len(future_real)} baris pembiayaan aktif dengan tgl_realisasi melebihi hari ini ({today.strftime('%d/%m/%Y')}), contoh: {_sample_date_rows(future_real)}. Kontrak aktif tidak mungkin terealisasi di masa depan. Periksa salah ketik tahun atau format tanggal pada kolom tgl_realisasi di berkas sumber, lalu unggah ulang.",
                "etl_active",
            ))
    if position_date is not None:
        after_pos = [
            (r.source_row_number, r.realization_date)
            for r in rows
            if r.realization_date is not None and r.realization_date > position_date
        ]
        if after_pos:
            blockers.append(Finding(
                "ACTIVE_REALIZATION_AFTER_POSITION",
                "blocking",
                "active",
                after_pos[0][0],
                "tgl_realisasi",
                f"Ditemukan {len(after_pos)} baris pembiayaan aktif dengan tgl_realisasi lebih maju daripada Tanggal Posisi laporan ({position_date.strftime('%d/%m/%Y')}), contoh: {_sample_date_rows(after_pos)}. Kontrak yang baru terealisasi setelah Tanggal Posisi tidak sesuai dengan cakupan laporan tersebut. Cocokkan Tanggal Posisi laporan atau perbaiki kolom tgl_realisasi pada berkas sumber.",
                "etl_active",
            ))
    return blockers


@dataclass(frozen=True)
class Source:
    path: Path
    sheet: str
    sha256: str
    byte_size: int

    def identity(self):
        return {"sha256": self.sha256, "sheet": self.sheet}


@dataclass(frozen=True)
class Finding:
    rule_code: str
    severity: str
    source: str | None
    source_row_number: int | None
    field_name: str | None
    message: str
    affected_function: str


@dataclass
class ActiveRow:
    source_row_number: int
    account_number: str = field(repr=False)
    marketing_code: str | None
    sector_code: str | None
    category: str
    recorded_category: str | None
    money: dict
    realization_date: date | None
    maturity_date: date | None
    contract_duration_days: int | None
    model_input_status: str
    optional: dict
    source_installment_principal: Decimal | None = None


@dataclass
class Candidate:
    active_source: Source
    reference_source: Source
    mapping_version: str
    schema_version: str
    validation_version: str
    ingestion_key: str
    reference_key: str
    marketing: dict
    sectors: dict
    rows: list[ActiveRow] = field(repr=False)
    findings: list[Finding]
    summary: dict
    position_date: date | None = None
    report_metadata: dict | None = None
    column_mapping: dict | None = None
    content_sha256: str = ""
    reference_mode: str = "file"
    db_reference_id: int | None = None

    def verify_sources(self):
        sources = (
            (self.active_source,)
            if self.reference_mode in ("db_fallback", "raw_code_fallback")
            else (self.active_source, self.reference_source)
        )
        for source in sources:
            if hashlib.sha256(source.path.read_bytes()).hexdigest() != source.sha256:
                raise CandidateValidationError("Sumber berubah setelah validasi; jalankan ulang persiapan.")


def _read_source(path, sheet, columns, *, fallback_mode=None, dataset_kind=None):
    path = Path(path).resolve()
    contents = path.read_bytes()
    result = read_xls(
        path, sheet, columns, verbose=False, file_contents=contents,
        fallback_mode=fallback_mode, dataset_kind=dataset_kind, return_meta=True,
    )
    if len(result) == 3:
        book, rows, meta = result
    else:
        book, rows = result
        header_keys = list(rows[0][1].keys()) if rows else []
        header_map = {k: k for k in header_keys}
        raw_pairs = [(k, k) for k in header_keys]
        meta = dict(
            sheet_name=sheet,
            sheet_fallback=False,
            available_sheets=[sheet],
            header_map=header_map,
            raw_headers=raw_pairs,
            column_mapping=build_column_mapping(header_map, raw_pairs, dataset_kind=dataset_kind) if dataset_kind else None,
        )
    source = Source(path, meta["sheet_name"], hashlib.sha256(contents).hexdigest(), len(contents))
    return source, book, rows, meta


def _raw(cell):
    return {"value": cell.value, "excel_type": cell.ctype} if cell is not None else None


def _optional_decimal(cell, precision, scale, nonnegative=False):
    if cell is None or cell.ctype not in (xlrd.XL_CELL_NUMBER, xlrd.XL_CELL_TEXT):
        raise ValueError("missing")
    raw = str(cell.value).strip()
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", raw):
        raise ValueError("format")
    value = Decimal(raw)
    if (not value.is_finite() or abs(value) >= Decimal(10) ** (precision - scale)
            or (nonnegative and value < 0)
            or value != value.quantize(Decimal(1).scaleb(-scale))):
        raise ValueError("range/precision")
    return value


def _find_sheet_case_insensitive(available_sheets, target):
    if target in available_sheets:
        return target
    wanted = target.strip().lower()
    for sheet in available_sheets:
        if sheet.strip().lower() == wanted:
            return sheet
    return None


def _build_reference_mappings(reference_rows, report):
    mappings = {}
    for code_col, name_col, max_name in (
        ("kode_group1", "deskripsi_group1", 150),
        ("kode_group2", "deskripsi_group2", 200),
    ):
        pairs = defaultdict(set)
        for row_number, row in reference_rows:
            try:
                code, name = text_value(row[code_col]), text_value(row[name_col])
                if len(code) > 30 or len(name) > max_name:
                    raise CandidateValidationError("Kode/nama kamus melebihi kapasitas skema.")
                pairs[code].add(name)
            except CandidateValidationError:
                report("REFERENCE_LENGTH", "blocking", "reference", row_number, code_col,
                       "Kode atau label melampaui kapasitas kolom.")
            except ValueError:
                report("REFERENCE_VALUE_INVALID", "warning", "reference", row_number, code_col,
                       "Pasangan kode/nama bukan teks terisi; tidak digunakan untuk kamus.")
        mapping = {}
        for code, names in pairs.items():
            if len(names) != 1:
                report("REFERENCE_CODE_CONFLICT", "blocking", "reference", None, code_col,
                       "Satu kode memiliki beberapa label; join ambigu ditolak.")
            else:
                mapping[code] = next(iter(names))
        mappings[code_col] = mapping
    return mappings


def prepare_candidate(active_path=ACTIVE_FILE, reference_path=REFERENCE_FILE, *,
                      active_sheet="SQLRESULT", reference_sheet="SQLRESULT1",
                      mapping_version=MAPPING_VERSION,
                      allow_sheet_fallback=False,
                      fallback_reference=None,
                      allow_missing_reference=False,
                      disable_inline_reference=False,
                      today=None,
                      position_date=None):
    """Validate both sources and preserve one row per account; no DB access.

    Identifiers accept Excel text only and trim boundary whitespace. Duplicate
    normalized account numbers block the candidate. No leading zeros are added.
    """
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,50}", mapping_version):
        raise CandidateValidationError("Versi pemetaan harus 1–50 karakter ASCII sederhana.")
    active, book, active_rows, active_meta = _read_source(
        active_path,
        active_sheet,
        ACTIVE_COLUMNS,
        fallback_mode="single_sheet" if allow_sheet_fallback else None,
        dataset_kind="active",
    )
    findings = []

    def report(rule, severity, source, row, column, message, function="etl_active"):
        findings.append(Finding(rule, severity, source, row, column, message, function))

    if active_meta["sheet_fallback"]:
        report(
            "ACTIVE_SHEET_FALLBACK",
            "information",
            "active",
            None,
            None,
            f"Sheet '{active_sheet}' tidak ditemukan; menggunakan satu-satunya sheet '{active.sheet}' karena seluruh kolom wajib aktif tersedia.",
            "etl_active",
        )

    reference_mode = "file"
    db_reference_id = None
    inline_sheet = (
        _find_sheet_case_insensitive(active_meta["available_sheets"], reference_sheet)
        if allow_missing_reference and not disable_inline_reference
        else None
    )
    if inline_sheet and inline_sheet.strip().lower() != active.sheet.strip().lower():
        try:
            reference, _, reference_rows, _ = _read_source(active_path, inline_sheet, REFERENCE_COLUMNS)
            mappings = _build_reference_mappings(reference_rows, report)
            reference_mode = "inline_sheet"
        except (ValueError, OSError, xlrd.XLRDError):
            inline_sheet = None

    if reference_mode != "inline_sheet":
        if not allow_missing_reference:
            reference, _, reference_rows, _ = _read_source(reference_path, reference_sheet, REFERENCE_COLUMNS)
            mappings = _build_reference_mappings(reference_rows, report)
            reference_mode = "file"
        else:
            loaded_external = False
            if reference_path is not None and Path(reference_path).is_file():
                try:
                    reference, _, reference_rows, _ = _read_source(reference_path, reference_sheet, REFERENCE_COLUMNS)
                    mappings = _build_reference_mappings(reference_rows, report)
                    reference_mode = "file"
                    loaded_external = True
                except (ValueError, OSError, xlrd.XLRDError):
                    loaded_external = False
            if not loaded_external:
                if fallback_reference is not None:
                    reference = Source(
                        Path(fallback_reference["stored_path"]),
                        fallback_reference["sheet_name"],
                        fallback_reference["file_sha256"],
                        int(fallback_reference["byte_size"]),
                    )
                    mappings = {
                        "kode_group1": dict(fallback_reference["marketing"]),
                        "kode_group2": dict(fallback_reference["sectors"]),
                    }
                    reference_mode = "db_fallback"
                    db_reference_id = int(fallback_reference["reference_dataset_version_id"])
                    report(
                        "REFERENCE_DICTIONARY_FALLBACK_DB",
                        "warning",
                        "active",
                        None,
                        reference_sheet,
                        f"Sheet kamus '{reference_sheet}' tidak ditemukan; menggunakan kamus referensi tersimpan di database (versi #{db_reference_id}).",
                        "grouping",
                    )
                else:
                    reference = Source(active.path, "__RAW_CODE_FALLBACK__", active.sha256, active.byte_size)
                    mappings = {"kode_group1": {}, "kode_group2": {}}
                    reference_mode = "raw_code_fallback"
                    report(
                        "REFERENCE_DICTIONARY_UNAVAILABLE",
                        "warning",
                        "active",
                        None,
                        reference_sheet,
                        f"Sheet kamus '{reference_sheet}' tidak ditemukan dan belum ada kamus tersimpan di database; kode marketing/sektor mentah tetap disimpan dan ditampilkan sebagai belum terpetakan.",
                        "grouping",
                    )

    present_headers = set(active_meta["header_map"])
    missing_optional = {
        col: note for col, _, note in ACTIVE_OPTIONAL_SPECS if col not in present_headers
    }
    for col, fallback_note in missing_optional.items():
        report("OPTIONAL_COLUMN_MISSING", "warning", "active", None, col, fallback_note, "optional_analytics")

    accounts, rows = set(), []
    for row_number, raw in active_rows:
        try:
            account = text_value(raw["no_rekening"])
            if len(account) > 100:
                raise ValueError("length")
        except ValueError:
            report("ACCOUNT_INVALID", "blocking", "active", row_number, "no_rekening",
                   f"Kolom no_rekening pada baris Excel {row_number} kosong, berupa angka (bukan teks), atau melebihi 100 karakter. Nomor rekening wajib berupa teks agar nol di awal tidak hilang. Format kolom no_rekening sebagai teks di Excel dan pastikan terisi, lalu unggah ulang.")
            continue
        if account in accounts:
            report("ACCOUNT_DUPLICATE", "blocking", "active", row_number, "no_rekening",
                   f"Nomor rekening pada baris Excel {row_number} duplikat dengan baris sebelumnya (termasuk setelah pemangkasan spasi). Satu versi aktif hanya boleh memuat satu baris per rekening agar total saldo tidak terhitung ganda. Hapus atau perbaiki baris duplikat pada berkas sumber lalu unggah ulang.")
        accounts.add(account)

        money = {}
        for column in MONEY_COLUMNS:
            try:
                money[column] = money_value(raw[column])
                if money[column] >= Decimal("1e18"):
                    raise ValueError("capacity")
            except (ValueError, InvalidOperation):
                report("CORE_MONEY_INVALID", "blocking", "active", row_number, column,
                       f"Kolom {column} pada baris Excel {row_number} kosong, negatif, memakai pemisah ribuan yang ambigu, atau melebihi dua desimal. Nominal inti wajib valid untuk menghitung total portofolio dan NPF. Perbaiki angka pada kolom {column} baris {row_number} lalu unggah ulang.")

        codes = {}
        for column, mapping in mappings.items():
            try:
                codes[column] = text_value(raw[column])
                if len(codes[column]) > 30:
                    raise CandidateValidationError("Kode kelompok melebihi 30 karakter.")
            except CandidateValidationError:
                report("GROUP_CODE_LENGTH", "blocking", "active", row_number, column,
                       "Kode kelompok melampaui kapasitas kolom.")
            except ValueError:
                codes[column] = None
            if codes.get(column) not in mapping:
                report("GROUP_UNMAPPED", "warning", "active", row_number, column,
                       "Kode belum terpetakan; kontrak tetap disimpan.", "grouping")

        try:
            recorded_category = text_value(raw["kolektibilitas"])
            if len(recorded_category) > 20:
                raise CandidateValidationError("Kolektibilitas melebihi 20 karakter.")
        except CandidateValidationError:
            report("COLLECTIBILITY_LENGTH", "blocking", "active", row_number, "kolektibilitas",
                   "Kategori sumber melampaui kapasitas kolom.")
            recorded_category = None
        except ValueError:
            recorded_category = None
        category = (recorded_category or "").upper()
        if category not in {"L", "KL", "D", "M"}:
            category = "UNKNOWN"
            report("COLLECTIBILITY_UNKNOWN", "warning", "active", row_number, "kolektibilitas",
                   "Kategori unknown; tidak dianggap Lancar.", "npf")

        dates = {}
        invalid_model = False
        for column in ("tgl_realisasi", "tgl_jatuh_tempo"):
            try:
                value = date_value(raw[column], book.datemode)
                if value.year < 1000:
                    raise ValueError("outside MySQL DATE range")
                dates[column] = value
            except (ValueError, OverflowError, xlrd.XLDateError):
                dates[column] = None
                invalid_model = True
                report("DATE_INVALID", "warning", "active", row_number, column,
                       json.dumps({"reason": "Tanggal tidak valid; analitik NULL", "raw": _raw(raw[column]),
                                   "datemode": book.datemode}, ensure_ascii=False), "duration/model")
        realization, maturity = dates["tgl_realisasi"], dates["tgl_jatuh_tempo"]
        if realization and maturity and maturity < realization:
            invalid_model = True
            maturity = None
            report("MATURITY_BEFORE_REALIZATION", "warning", "active", row_number, "tgl_jatuh_tempo",
                   json.dumps({"reason": "Jatuh tempo mendahului realisasi; jatuh tempo analitik dan durasi NULL",
                               "raw": _raw(raw["tgl_jatuh_tempo"]),
                               "realization_raw": _raw(raw["tgl_realisasi"]), "datemode": book.datemode},
                              ensure_ascii=False), "duration/model")
        duration = (maturity - realization).days if maturity and realization else None
        optional = {}
        for source_col, target_col, precision, scale, nonnegative in (
            ("sisa_margin", "remaining_margin", 20, 2, False),
            ("bi_margin", "recorded_margin", 18, 6, False),
            ("bi_jangka_waktu", "recorded_tenor", 10, 2, True),
        ):
            if source_col in missing_optional:
                optional[target_col] = None
                invalid_model = True
                continue
            try:
                optional[target_col] = _optional_decimal(raw.get(source_col), precision, scale, nonnegative)
                if target_col == "recorded_tenor" and optional[target_col] == 0:
                    raise ValueError("zero tenor")
            except (ValueError, InvalidOperation):
                optional[target_col] = None
                invalid_model = True
                report("OPTIONAL_NUMBER_INVALID", "warning", "active", row_number, source_col,
                       json.dumps({"reason": "Atribut opsional tidak valid; disimpan NULL", "raw": _raw(raw.get(source_col))},
                                  ensure_ascii=False), "optional_analytics/model")

        for source_col, target_col, max_len in (
            ("satuan_waktu_angsuran", "installment_unit_code", 20),
            ("akad", "contract_type_code", 30),
            ("jenis_pinjaman", "financing_type_code", 30),
            ("type_pinjaman", "financing_subtype_code", 30),
        ):
            if source_col in missing_optional:
                optional[target_col] = None
                continue
            value_cell = raw.get(source_col)
            value = None
            if value_cell is not None and value_cell.ctype == xlrd.XL_CELL_TEXT:
                value = value_cell.value.strip() or None
            elif (source_col == "akad" and value_cell is not None
                  and value_cell.ctype == xlrd.XL_CELL_NUMBER
                  and float(value_cell.value).is_integer()):
                # Existing export stores akad as an integer. No zero-padding.
                value = str(int(value_cell.value))
            if value is not None and len(value) > max_len:
                value = None
            optional[target_col] = value

        installment = None
        if "angsuran_pokok" in raw:
            try:
                installment = _optional_decimal(raw["angsuran_pokok"], 20, 2, True)
            except (ValueError, InvalidOperation):
                report("INSTALLMENT_PRINCIPAL_INVALID", "warning", "active", row_number, "angsuran_pokok",
                       json.dumps({"reason": "Angsuran pokok sumber tidak valid; analitik NULL", "raw": _raw(raw["angsuran_pokok"])}),
                       "source_installment")
        rows.append(ActiveRow(row_number, account, codes.get("kode_group1"), codes.get("kode_group2"),
                              category, recorded_category, money, realization, maturity, duration,
                              "ineligible" if invalid_model else "not_checked", optional, installment))

    report("POSITION_DATE_UNKNOWN", "warning", None, None, "position_date",
           "Tanggal posisi tetap NULL/unknown; tren posisi dan pengingat berbasis posisi dibatasi.", "position/trends")
    if any("angsuranke" in raw for _, raw in active_rows):
        report("INSTALLMENT_SEQUENCE_UNVERIFIED", "warning", "active", None, "angsuranke",
               "Kolom sumber tidak digunakan sebagai urutan angsuran atau fitur model; raw tetap pada sumber.", "installment/model")
    margin_cells = [raw.get("tunggakan_basil") for _, raw in active_rows]
    if margin_cells and all(c is not None and str(c.value) in {"0", "0.0"} for c in margin_cells):
        report("MARGIN_ARREARS_ALL_ZERO", "warning", "active", None, "tunggakan_basil",
               "Seluruh nilai sumber nol; bukan bukti tidak ada tunggakan margin dan tidak dipakai sebagai indikator.", "margin_arrears")
    if not active_rows:
        report("ACTIVE_EMPTY", "blocking", "active", None, None,
               "Sheet pembiayaan aktif tidak memiliki baris data. Sistem memerlukan minimal 1 kontrak aktif untuk divalidasi. Pastikan berkas ekspor berisi baris data kontrak lalu unggah ulang.")
    current_day = today if today is not None else date.today()
    findings.extend(check_active_row_dates(rows, today=current_day, position_date=position_date))
    if any(f.severity == "blocking" for f in findings):
        raise CandidateValidationError(
            "Validasi wajib gagal; kandidat tidak dimuat.",
            findings,
            column_mapping=active_meta["column_mapping"],
        )

    summary = {
        "rows": len(rows), "unique_accounts": len(accounts),
        "totals": {col: sum((row.money[col] for row in rows), Decimal("0.00")) for col in MONEY_COLUMNS},
        "collectibility": dict(Counter(row.category for row in rows)),
        "unmapped_marketing": sum(row.marketing_code not in mappings["kode_group1"] for row in rows),
        "unmapped_sector": sum(row.sector_code not in mappings["kode_group2"] for row in rows),
    }
    identity = {"active": active.identity(), "reference": reference.identity(),
                "mapping": mapping_version, "schema": SCHEMA_VERSION, "validation": VALIDATION_VERSION,
                "source_system": SOURCE_SYSTEM}
    if reference_mode != "file":
        identity["reference_mode"] = reference_mode
    if db_reference_id is not None:
        identity["db_reference_id"] = db_reference_id
    # The optional extraction has its own identity; never enrich an existing
    # published fact in place, even when source bytes are identical.
    if any("angsuran_pokok" in raw for _, raw in active_rows):
        identity["optional_installment_extraction"] = "source-installment-v1"
    ref_payload = {"reference": reference.identity(), "mapping": mapping_version,
                   "schema": SCHEMA_VERSION, "validation": VALIDATION_VERSION}
    if reference_mode == "raw_code_fallback":
        ref_payload["reference_mode"] = "raw_code_fallback"
    reference_key = (
        fallback_reference["reference_key"]
        if reference_mode == "db_fallback" and fallback_reference and fallback_reference.get("reference_key")
        else fingerprint(ref_payload)
    )
    content_sha256 = active_content_digest(rows)
    return Candidate(
        active, reference, mapping_version, SCHEMA_VERSION, VALIDATION_VERSION,
        fingerprint(identity), reference_key, mappings["kode_group1"], mappings["kode_group2"],
        rows, findings, summary,
        column_mapping=active_meta["column_mapping"],
        content_sha256=content_sha256,
        reference_mode=reference_mode,
        db_reference_id=db_reference_id,
    )
