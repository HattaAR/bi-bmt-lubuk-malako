from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import sys

import xlrd


ROOT = Path(__file__).resolve().parents[2]

ACTIVE_FILE = ROOT / "data" / "raw" / "aktif" / "1.XLS"
REFERENCE_FILE = ROOT / "data" / "raw" / "pendukung" / "SQLRESULT1.XLS"

MONEY_COLUMNS = (
    "jml_pinjaman",
    "saldo_nominatif",
    "tunggakan_pokok",
)

ACTIVE_REQUIRED_SPECS = (
    ("no_rekening", "dim_rekening.account_number", "Identitas unik kontrak aktif"),
    ("jml_pinjaman", "fact_pembiayaan_aktif.original_principal", "Nominal awal pembiayaan & tab Nominal Awal"),
    ("saldo_nominatif", "fact_pembiayaan_aktif.outstanding_principal", "Sisa pokok, NPF, simulasi pokok, & K-Means"),
    ("tunggakan_pokok", "fact_pembiayaan_aktif.overdue_principal", "Tunggakan pokok, Perlu Ditinjau, & K-Means"),
    ("kolektibilitas", "dim_kolektibilitas.collectibility_code", "Status kolektibilitas, NPF (KL/D/M), & Perlu Ditinjau"),
    ("tgl_realisasi", "fact_pembiayaan_aktif.realization_date_key", "Tanggal realisasi & durasi akad"),
    ("tgl_jatuh_tempo", "fact_pembiayaan_aktif.maturity_date_key", "Halaman Jatuh Tempo Pembiayaan & durasi akad"),
    ("kode_group1", "dim_marketing.marketing_code", "Pengelompokan & filter Marketing"),
    ("kode_group2", "dim_sektor.sector_code", "Pengelompokan & filter Sektor usaha"),
)

ACTIVE_OPTIONAL_SPECS = (
    ("sisa_margin", "fact_pembiayaan_aktif.remaining_margin", "Sisa margin pada Detail Pembiayaan tidak tersedia (NULL)."),
    ("bi_margin", "fact_pembiayaan_aktif.recorded_margin", "Margin tercatat disimpan NULL."),
    ("bi_jangka_waktu", "fact_pembiayaan_aktif.recorded_tenor", "Tab Tenor Tercatat & tenor sumber di Detail akan tampil tidak diketahui (NULL)."),
    ("angsuran_pokok", "fact_pembiayaan_aktif.source_installment_principal", "Angsuran pokok sumber pada Detail tidak tersedia (NULL)."),
    ("satuan_waktu_angsuran", "fact_pembiayaan_aktif.installment_unit_code", "Kode satuan periode tenor disimpan NULL."),
    ("akad", "fact_pembiayaan_aktif.contract_type_code", "Kode akad sumber disimpan NULL."),
    ("jenis_pinjaman", "fact_pembiayaan_aktif.financing_type_code", "Kode jenis pembiayaan sumber disimpan NULL."),
    ("type_pinjaman", "fact_pembiayaan_aktif.financing_subtype_code", "Kode subtipe pembiayaan sumber disimpan NULL."),
)

HISTORICAL_REQUIRED_SPECS = (
    ("tgl_realisasi", "fact_pembiayaan_historis.realization_date", "Tanggal realisasi kontrak selesai"),
    ("tgl_jatuh_tempo", "fact_pembiayaan_historis.original_maturity_date", "Tanggal jatuh tempo awal & durasi akad"),
    ("tgl_akhir_trans", "fact_pembiayaan_historis.completion_date", "Tanggal penyelesaian & status keterlambatan"),
)

HISTORICAL_OPTIONAL_SPECS = (
    ("jml_pinjaman", "fact_pembiayaan_historis.original_principal", "Filter Kelompok Nominal pada Evaluasi Pembiayaan Selesai tidak tersedia (NULL)."),
)

ACTIVE_COLUMNS = {col for col, _, _ in ACTIVE_REQUIRED_SPECS}
ACTIVE_OPTIONAL_COLUMNS = {col for col, _, _ in ACTIVE_OPTIONAL_SPECS}
HISTORICAL_REQUIRED_COLUMNS = {col for col, _, _ in HISTORICAL_REQUIRED_SPECS}
HISTORICAL_OPTIONAL_COLUMNS = {col for col, _, _ in HISTORICAL_OPTIONAL_SPECS}

REFERENCE_COLUMNS = {
    "kode_group1",
    "deskripsi_group1",
    "kode_group2",
    "deskripsi_group2",
}

HEADER_ALIASES = {
    "norek": "no_rekening",
    "no_rek": "no_rekening",
    "nomor_rekening": "no_rekening",
    "rekening": "no_rekening",
    "jumlah_pinjaman": "jml_pinjaman",
    "nominal_pinjaman": "jml_pinjaman",
    "nominal_awal": "jml_pinjaman",
    "plafon": "jml_pinjaman",
    "sisa_pokok": "saldo_nominatif",
    "outstanding": "saldo_nominatif",
    "kol": "kolektibilitas",
    "kolek": "kolektibilitas",
    "tanggal_realisasi": "tgl_realisasi",
    "tanggal_jatuh_tempo": "tgl_jatuh_tempo",
    "tgl_jth_tempo": "tgl_jatuh_tempo",
    "tanggal_akhir_trans": "tgl_akhir_trans",
    "tgl_selesai": "tgl_akhir_trans",
    "tanggal_selesai": "tgl_akhir_trans",
    "jangka_waktu": "bi_jangka_waktu",
    "tenor": "bi_jangka_waktu",
    "kode_marketing": "kode_group1",
    "kode_sektor": "kode_group2",
    "nama_marketing": "deskripsi_group1",
    "nama_sektor": "deskripsi_group2",
}

KNOWN_CANONICAL_COLUMNS = (
    ACTIVE_COLUMNS
    | ACTIVE_OPTIONAL_COLUMNS
    | HISTORICAL_REQUIRED_COLUMNS
    | HISTORICAL_OPTIONAL_COLUMNS
    | REFERENCE_COLUMNS
    | {"angsuranke", "tunggakan_basil"}
)


class MissingRequiredColumnsError(ValueError):
    def __init__(self, message, *, missing_columns=(), column_mapping=None, sheet_name=None, available_sheets=()):
        super().__init__(message)
        self.missing_columns = tuple(sorted(missing_columns))
        self.column_mapping = column_mapping
        self.sheet_name = sheet_name
        self.available_sheets = tuple(available_sheets)


def normalize_header(raw):
    text = str(raw).strip()
    if not text:
        return ""
    lowered = text.lower()
    underscored = re.sub(r"[\s\-]+", "_", lowered)
    if lowered in KNOWN_CANONICAL_COLUMNS:
        return lowered
    if underscored in KNOWN_CANONICAL_COLUMNS:
        return underscored
    if underscored in HEADER_ALIASES:
        return HEADER_ALIASES[underscored]
    return lowered


def build_column_mapping(header_map, raw_headers, *, dataset_kind):
    if dataset_kind == "historical":
        req_specs, opt_specs = HISTORICAL_REQUIRED_SPECS, HISTORICAL_OPTIONAL_SPECS
    else:
        req_specs, opt_specs = ACTIVE_REQUIRED_SPECS, ACTIVE_OPTIONAL_SPECS
    known = {col for col, _, _ in req_specs} | {col for col, _, _ in opt_specs}
    rows = []
    missing_required = []
    missing_optional = []
    for col, field, desc in req_specs:
        src = header_map.get(col)
        if src is not None:
            rows.append(dict(canonical=col, system_field=field, tier="required", source_header=src,
                             status="mapped", note=desc))
        else:
            missing_required.append(col)
            rows.append(dict(canonical=col, system_field=field, tier="required", source_header=None,
                             status="required_missing", note=f"Kolom wajib tidak ditemukan ({desc})."))
    for col, field, fallback_note in opt_specs:
        src = header_map.get(col)
        if src is not None:
            rows.append(dict(canonical=col, system_field=field, tier="optional", source_header=src,
                             status="mapped", note="Terpetakan dari berkas sumber."))
        else:
            missing_optional.append((col, fallback_note))
            rows.append(dict(canonical=col, system_field=field, tier="optional", source_header=None,
                             status="optional_missing", note=fallback_note))
    ignored = [raw for raw, canon in raw_headers if canon and canon not in known]
    return dict(
        dataset_kind=dataset_kind,
        rows=rows,
        missing_required=missing_required,
        missing_optional=missing_optional,
        ignored_count=len(ignored),
        ignored_headers=ignored,
    )

# Pembanding untuk file awal proyek, bukan aturan semua unggahan.
INITIAL_TOTALS = {
    "jml_pinjaman": Decimal("9654562435.00"),
    "saldo_nominatif": Decimal("6497629974.00"),
    "tunggakan_pokok": Decimal("213735116.00"),
}

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "may": 5, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _select_sheet_name(available_sheets, preferred_sheet, fallback_mode):
    if not available_sheets:
        raise ValueError("Workbook tidak memiliki sheet.")
    if preferred_sheet in available_sheets:
        return preferred_sheet, False
    lower_map = {name.strip().lower(): name for name in available_sheets}
    if preferred_sheet and preferred_sheet.strip().lower() in lower_map:
        return lower_map[preferred_sheet.strip().lower()], False
    if fallback_mode == "single_sheet":
        if len(available_sheets) == 1:
            return available_sheets[0], True
        raise ValueError(
            f"Sheet '{preferred_sheet}' tidak ditemukan dan workbook memiliki lebih dari satu sheet ({list(available_sheets)})."
        )
    if fallback_mode == "first_sheet":
        return available_sheets[0], True
    raise ValueError(
        f"Sheet '{preferred_sheet}' tidak ditemukan. Sheet tersedia: {list(available_sheets)}"
    )


def read_xls(path, sheet_name, required_columns, *, verbose=True, file_contents=None,
             fallback_mode=None, dataset_kind=None, return_meta=False):
    if not path.is_file():
        raise FileNotFoundError(f"File tidak ditemukan: {path}")

    from src.etl.excel_reader import open_book, MAX_CELLS
    book = open_book(path, file_contents)
    available_sheets = list(book.sheet_names())
    try:
        selected_sheet, used_fallback = _select_sheet_name(available_sheets, sheet_name, fallback_mode)
    except ValueError as error:
        if hasattr(book, "release_resources"):
            book.release_resources()
        raise ValueError(f"{path.name}: {error}") from None

    sheet = book.sheet_by_name(selected_sheet)
    if sheet.nrows and len(sheet.row_values(0)) * sheet.nrows > MAX_CELLS:
        raise ValueError("Workbook melampaui batas sel pemeriksaan.")

    if sheet.nrows == 0:
        raise ValueError(f"{path.name}: sheet '{selected_sheet}' kosong.")

    raw_header_values = [str(value).strip() for value in sheet.row_values(0)]
    headers = [normalize_header(raw) for raw in raw_header_values]
    raw_pairs = list(zip(raw_header_values, headers))

    duplicates = [
        name for name, count in Counter(headers).items()
        if name and count > 1
    ]

    if duplicates:
        raise ValueError(
            f"{path.name}: nama kolom berulang setelah normalisasi: {duplicates}"
        )

    header_map = {canon: raw for raw, canon in raw_pairs if canon}
    col_mapping = build_column_mapping(header_map, raw_pairs, dataset_kind=dataset_kind) if dataset_kind else None
    missing = set(required_columns) - set(header_map)

    if missing:
        missing_list = sorted(missing)
        raise MissingRequiredColumnsError(
            f"{path.name}: kolom wajib tidak ditemukan pada sheet '{selected_sheet}': {', '.join(missing_list)}",
            missing_columns=missing_list,
            column_mapping=col_mapping,
            sheet_name=selected_sheet,
            available_sheets=available_sheets,
        )

    rows = []
    blank_rows = 0

    for index in range(1, sheet.nrows):
        cells = sheet.row(index)

        if all(str(cell.value).strip() == "" for cell in cells):
            blank_rows += 1
            continue

        row = {
            name: cells[column]
            for column, name in enumerate(headers)
            if name
        }

        # Nomor baris asli Excel, termasuk baris header.
        rows.append((index + 1, row))

    if verbose:
        print(f"\nFile: {path.name}")
        print(f"Sheet: {selected_sheet}")
        print(f"Baris data: {len(rows)}")
        print(f"Kolom: {len(headers)}")
        print(f"Baris kosong dilewati: {blank_rows}")

    if not rows:
        raise ValueError(f"{path.name}: tidak ada baris data.")

    if return_meta:
        meta = dict(
            sheet_name=selected_sheet,
            sheet_fallback=used_fallback,
            available_sheets=available_sheets,
            header_map=header_map,
            raw_headers=raw_pairs,
            column_mapping=col_mapping,
        )
        return book, rows, meta

    return book, rows


def text_value(cell):
    # Kode dan nomor rekening harus tetap berupa teks.
    # Tidak menebak nol di depan apabila sumbernya numerik.
    if cell.ctype != xlrd.XL_CELL_TEXT:
        raise ValueError("harus berupa teks pada Excel")

    value = str(cell.value).strip()

    if not value:
        raise ValueError("kosong")

    return value


def money_value(cell):
    if cell.ctype not in (xlrd.XL_CELL_NUMBER, xlrd.XL_CELL_TEXT):
        raise ValueError("bukan nominal yang valid")

    raw = str(cell.value).strip()

    # Tidak menebak arti titik/koma pemisah ribuan.
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", raw):
        raise ValueError("format nominal kosong atau ambigu")

    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("nominal tidak dapat dibaca")

    if not value.is_finite() or value < 0:
        raise ValueError("nominal negatif atau tidak valid")

    if value != value.quantize(Decimal("0.01")):
        raise ValueError("nominal memiliki lebih dari dua desimal")

    return value


def date_value(cell, datemode):
    if cell.ctype == xlrd.XL_CELL_DATE:
        return xlrd.xldate_as_datetime(cell.value, datemode).date()

    if cell.ctype != xlrd.XL_CELL_TEXT:
        raise ValueError("tanggal bukan teks atau tanggal Excel")

    raw = str(cell.value).strip()

    # Format pada ekspor yang diperiksa: 21-Jul-16.
    match = re.fullmatch(r"(\d{1,2})-([A-Za-z]{3})-(\d{2}|\d{4})", raw)

    if match:
        day, month_text, year_text = match.groups()
        month = MONTHS.get(month_text.lower())

        if month is None:
            raise ValueError("nama bulan tidak dikenali")

        year = int(year_text)

        # Aturan eksplisit untuk tahun dua digit:
        # 00–68 = 2000–2068; 69–99 = 1969–1999.
        if len(year_text) == 2:
            year += 2000 if year <= 68 else 1900

        return date(year, month, int(day))

    # Format alternatif yang tidak ambigu.
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"format tanggal tidak dikenali: {raw!r}")


def rupiah(value):
    formatted = f"{value:,.2f}"
    return "Rp" + formatted.translate(str.maketrans(",.", ".,"))


def main():
    findings = []

    def report(level, source, row, field, message):
        findings.append((level, source, row, field, message))

    print("VALIDASI AWAL DATA PEMBIAYAAN AKTIF")
    print("Tidak menulis ke MySQL dan tidak mengubah Excel.")

    active_book, active_rows = read_xls(
        ACTIVE_FILE, "SQLRESULT", ACTIVE_COLUMNS
    )

    _, reference_rows = read_xls(
        REFERENCE_FILE, "SQLRESULT1", REFERENCE_COLUMNS
    )

    # Membentuk kamus kode -> nama, tanpa menggabungkan baris kontrak.
    mappings = {}

    for code_column, name_column, label in (
        ("kode_group1", "deskripsi_group1", "marketing"),
        ("kode_group2", "deskripsi_group2", "sektor"),
    ):
        candidates = defaultdict(set)

        for row_number, row in reference_rows:
            try:
                code = text_value(row[code_column])
                name = text_value(row[name_column])
                candidates[code].add(name)
            except ValueError as error:
                report(
                    "WARNING", "referensi", row_number,
                    code_column, str(error)
                )

        mapping = {}

        for code, names in candidates.items():
            if len(names) == 1:
                mapping[code] = next(iter(names))
            else:
                report(
                    "WARNING", "referensi", "-",
                    code_column,
                    f"Kode {code!r} memiliki beberapa nama: "
                    f"{sorted(names)}. Tidak dipetakan otomatis."
                )

        mappings[code_column] = mapping

        print(f"\nReferensi {label}:")
        for code, name in sorted(mapping.items()):
            print(f"- {code}: {name}")

    accounts = {}
    totals = {column: Decimal("0") for column in MONEY_COLUMNS}
    invalid_money = Counter()
    collectibility = Counter()
    dates = {"tgl_realisasi": [], "tgl_jatuh_tempo": []}
    unmapped = Counter()

    for row_number, row in active_rows:
        try:
            account = text_value(row["no_rekening"])

            if len(account) > 100:
                raise ValueError("panjang nomor rekening melebihi 100 karakter")

            if account in accounts:
                report(
                    "BLOCKING", "aktif", row_number, "no_rekening",
                    f"Berulang dengan baris Excel {accounts[account]}."
                )
            else:
                accounts[account] = row_number

        except ValueError as error:
            report(
                "BLOCKING", "aktif", row_number,
                "no_rekening", str(error)
            )

        for column in MONEY_COLUMNS:
            try:
                totals[column] += money_value(row[column])
            except ValueError as error:
                invalid_money[column] += 1
                report(
                    "BLOCKING", "aktif", row_number,
                    column, str(error)
                )

        try:
            category = text_value(row["kolektibilitas"]).upper()
        except ValueError:
            category = "UNKNOWN"

        if category not in {"L", "KL", "D", "M"}:
            report(
                "WARNING", "aktif", row_number, "kolektibilitas",
                "Kategori tidak dikenali; NPF belum boleh dinyatakan lengkap."
            )
            category = "UNKNOWN"

        collectibility[category] += 1

        for column in mappings:
            try:
                code = text_value(row[column])
            except ValueError:
                code = ""

            if code not in mappings[column]:
                unmapped[column] += 1
                report(
                    "WARNING", "aktif", row_number, column,
                    "Kode tidak memiliki pemetaan nama yang pasti."
                )

        parsed_dates = {}

        for column in dates:
            try:
                parsed = date_value(row[column], active_book.datemode)
                parsed_dates[column] = parsed
                dates[column].append(parsed)
            except ValueError as error:
                report(
                    "WARNING", "aktif", row_number,
                    column, str(error)
                )

        realization = parsed_dates.get("tgl_realisasi")
        maturity = parsed_dates.get("tgl_jatuh_tempo")

        if realization and maturity and maturity < realization:
            report(
                "WARNING", "aktif", row_number, "tgl_jatuh_tempo",
                "Jatuh tempo lebih awal daripada realisasi."
            )

    print("\nRINGKASAN PEMERIKSAAN")
    print(f"Jumlah baris aktif: {len(active_rows)}")
    print(f"Rekening unik yang terbaca: {len(accounts)}")

    print("\nTotal nominal:")
    for column, total in totals.items():
        if invalid_money[column]:
            print(
                f"- {column}: TOTAL BELUM VALID "
                f"({invalid_money[column]} baris bermasalah)"
            )
        else:
            print(f"- {column}: {rupiah(total)}")
            comparison = (
                "SESUAI" if total == INITIAL_TOTALS[column]
                else "BERBEDA"
            )
            print(f"  Pembanding file awal proyek: {comparison}")

    print("\nJumlah per kolektibilitas:")
    for category in ("L", "KL", "D", "M", "UNKNOWN"):
        print(f"- {category}: {collectibility[category]}")

    print("\nPemetaan nama:")
    print(f"- Marketing belum terpetakan: {unmapped['kode_group1']}")
    print(f"- Sektor belum terpetakan: {unmapped['kode_group2']}")

    print("\nRentang tanggal yang berhasil dibaca:")
    for column, values in dates.items():
        if values:
            print(f"- {column}: {min(values)} s.d. {max(values)}")
        else:
            print(f"- {column}: tidak tersedia")

    report(
        "WARNING", "metadata", "-", "position_date",
        "Tanggal posisi resmi belum dikonfirmasi; tetap NULL. "
        "Tidak diambil otomatis dari tanggal transaksi atau tanggal hari ini."
    )

    counts = Counter(item[0] for item in findings)

    print("\nTEMUAN VALIDASI")
    print(f"BLOCKING: {counts['BLOCKING']}")
    print(f"WARNING: {counts['WARNING']}")

    # Masalah yang menghalangi pemuatan ditampilkan lebih dahulu.
    ordered = sorted(findings, key=lambda item: item[0] != "BLOCKING")

    for level, source, row_number, field, message in ordered[:40]:
        print(
            f"[{level}] {source} | baris {row_number} | "
            f"{field}: {message}"
        )

    if len(findings) > 40:
        print(f"... {len(findings) - 40} temuan lainnya tidak ditampilkan.")

    if counts["BLOCKING"]:
        print("\nHASIL: perlu memperbaiki masalah sebelum pemuatan data.")
        return 1

    print("\nHASIL: pemeriksaan awal tidak menemukan masalah blocking.")
    print("Warning tetap dicatat dan ditinjau sesuai fungsi dashboard.")
    print("Ini belum memvalidasi seluruh kolom atau kelayakan fitur model.")
    print("Belum ada data yang dimasukkan atau dipublikasikan ke MySQL.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, ValueError, xlrd.XLRDError) as error:
        print(f"\nVALIDASI BERHENTI: {error}")
        sys.exit(1)
