# Kesiapan teknis LightGBM enam fitur

**Goal:** audit estimator dan preprocessing terisolasi, hanya inferensi sintetis;
belum mengaktifkan scoring aplikasi.

**Architecture:** environment `venv/lightgbm_6fitur_audit/` yang sudah tercakup
aturan ignore `venv/`; transformasi murni di `src/services/model_features.py`
tanpa database, loader UI atau efek samping. Inspeksi artefak dan smoke test
melalui skrip audit, dengan versi dan SHA diverifikasi sebelum deserialisasi.

**Spec:** instruksi pengguna 4 November 2026 dan `docs/MODEL_READINESS.md`.
Konfirmasi definisi/satuan adalah pernyataan pengguna, bukan audit independen;
riwayat perubahan jatuh tempo tetap belum diketahui.

- [x] Simpan baseline DB/raw/dev/dependensi aplikasi/artefak/staging; hasil akhir semuanya cocok.
- [x] Temukan interpreter dan notebook/ekspor yang benar-benar tersedia: Python lokal 3.13.9; notebook/kode ekspor tidak ditemukan pada lokasi diperiksa. Perbedaan patch dari 3.13.18 dicatat, tidak disamarkan.
- [x] Buat venv terpisah dan pasang ketujuh versi paket ekspor persis; pip check lulus, lock transitif tersimpan. Tidak mengubah interpreter/dependensi aplikasi.
- [x] SHA cocok; 12 pemeriksaan estimator aktual lulus, enam fitur, kelas [0,1], objective binary dan 50 tree.
- [x] Tes gagal dahulu untuk enam fitur, tanggal/NULL/nol/pecahan/nonfinite dan urutan/tipe; transformasi murni tanpa imputation/scaling/konversi satuan selesai.
- [x] Tiga record inferensi sintetis lulus; bukan parity Colab. Delapan tes preprocessing dan enam tes estimator/sintetis lulus.
- [x] Satu sel Colab tersedia dan diuji dengan split/raw sintetis; hash lama tetap belum terverifikasi bila fungsi asli tidak tersedia. Tidak training atau membuat ulang split.
- [x] Laporan, kompilasi, 15 tes terarah, integritas dan ignore selesai; tidak mengaktifkan aplikasi/model.

Bukti: `docs/screenshots/model-technical-readiness/estimator.json`,
`synthetic-smoke.json`, `tests.json`, `integrity-before.json`, `integrity-after.json`.
Penghambat persetujuan integrasi: parity Colab/split/evaluasi penuh, perbedaan
patch Python dan kebijakan penggunaan record yang jatuh temponya pernah berubah.
Konfirmasi umum definisi/satuan sudah dicatat sebagai pernyataan pengguna.

Tidak ada prediksi produksi, penulisan DB, perubahan .venv aplikasi/requirements/
dev.cmd, UI atau akun. Tidak ada commit/push maupun penghentian server pengguna.
