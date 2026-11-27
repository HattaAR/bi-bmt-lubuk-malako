# Model & Metodologi — Implementation Plan

**Goal:** Satu halaman informatif executive dengan tiga tab sesuai referensi,
status bukti eksperimen yang jujur, serta definisi data/KPI yang berlaku.

**Architecture:** Gunakan navigasi, guard, Inter dan sidebar existing. Inventaris
model lokal hanya membaca metadata nama berkas, tidak mengeksekusi notebook atau
memuat pickle/joblib. Metadata publikasi memakai pembaca read-only existing dalam
satu snapshot. Konten yang belum mempunyai bukti tetap unavailable/unverified.

**Tech stack:** Python, Streamlit 1.66.1, MySQL existing, unittest/AppTest dan
Chrome/CDP. Tidak menambah dependensi, skema, training atau scoring.

**Spec:** Permintaan pengguna 26 Oktober 2026; AGENTS.md §16–17, PRD.md §14–16,
DESIGN.md §21, tiga pasangan model_metodologi_* pada references/pimpinan.

## Constraints

- User mengotorisasi implementasi dari referensi yang dipilih; tidak meminta
  ulang persetujuan desain atau mengubah konsep visual.
- Tidak ada notebook, artefak model atau hasil evaluasi di workspace saat audit
  awal (termasuk berkas ignored). Jangan menggunakan angka/klaim HTML sebagai hasil.
- SQLRESULT1 adalah kamus, 1.XLS sumber aktif, SQLRESULT sumber historis terpisah.
- Tanggal posisi tidak ditebak. NPF tidak memakai tunggakan sebagai pembilang.
- Simulasi pokok bulanan saja; tidak ada margin/biaya/penghematan/skor baru.
- Semua fixture/write hanya bi_bmt_test_*. Tidak mengubah produksi atau Excel.

## Tasks

- [x] Baca tiga screenshot/HTML, aturan, dokumentasi data dan kode model yang ada.
- [x] Tulis tes bukti hilang/untrusted, definisi/pencarian, tiga tab, guard dan navigasi;
  jalankan RED sebelum implementasi.
- [x] Implementasi src/services/methodology.py (inventaris/status/definisi),
  src/ui/executive/methodology.py (presentasi), pages/executive/methodology.py dan CSS scoped.
- [x] Aktifkan satu halaman navigasi dan sidebar; sesuaikan tes sidebar terdampak.
- [x] Jalankan tes terarah di DB terpisah; tidak mengulang suite tak terdampak.
- [x] Browser app.py asli dengan akun sintetis: tiga tab, pencarian, evaluasi,
  expander/download, keyboard, sidebar, navigasi dan regresi login/Beranda.
- [x] Bandingkan reference/app pada 1366×768, 1440×900, 982×776 DPR 1,25;
  periksa font aktual, proporsi, overflow; perbaiki perbedaan utama.
- [x] Kompilasi, fingerprint DB/Excel, dokumentasi sumber/batas, screenshot final;
  bersihkan rahasia sementara dan matikan hanya server uji milik tugas ini.

Perintah tes: `.venv/Scripts/python.exe -m unittest tests.test_methodology -v`;
set BI_BMT_MYSQL_TESTS=1 dan BI_BMT_TEST_DB=bi_bmt_test_methodology_suite.
Browser mengikuti harness app.py existing, tanpa bypass autentikasi.

Hasil: tujuh kasus unik lulus; satu UI terdampak diulang sesudah perapian. Browser
fungsi lengkap dan sembilan layout final lulus; bukti, perbedaan visual, serta
keterbatasan ada di docs/MODEL_METHODOLOGY.md. Tidak ada hasil model terverifikasi
yang ditemukan; tidak memilih model atau mengaktifkan scoring. Pekerjaan
historis produksi dan verifikasi artefak tetap terpisah.
