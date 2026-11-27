# Layanan KPI aktif

Spesifikasi: instruksi pengguna, PRD.md bagian KPI, dan DATA_ARCHITECTURE.md.
Tidak mengubah pembaca existing, skema, publikasi, sumber, autentikasi, atau model.

- [x] Tulis dan jalankan tes gagal untuk formula, filter ID, empty/no publication,
  zero outstanding, unknown, anomali tanggal, serta snapshot versi.
- [x] Implementasikan get_active_kpis() dengan transaksi READ ONLY REPEATABLE READ,
  satu pembacaan current_publications, dan satu agregasi per kategori.
- [x] Tambahkan CLI read-only tanpa identitas rekening; keluaran Decimal sebagai teks.
- [x] Uji menggunakan database bi_bmt_test_* dan jalankan CLI baca-saja di bi_bmt.
- [x] Rekonsiliasi kontrol awal dan fingerprint bi_bmt sebelum/sesudah.
- [x] Dokumentasikan formula, status, filter, perintah CLI, dan hasil aktual.

69 tes lulus tanpa skip; kompilasi Python lulus. Kontrol nominal awal cocok,
kontrak menunggak 62, outstanding KL/D/M 260089849.00, NPF 4.002841806...%.
Fingerprint seluruh isi bi_bmt sebelum/sesudah identik; pointer publikasi,
akun, kamus, fakta, dan temuan tidak berubah.
