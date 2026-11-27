# Layanan inferensi enam fitur — implementasi terisolasi

**Tujuan:** layanan terpusat tanpa UI, database, training atau perubahan environment utama.
**Spesifikasi:** instruksi pengguna 8 November; MODEL_READINESS dan MODEL_COLAB_VERIFICATION.
**Desain:** loader hanya menerima artefak tepercaya lokal dan hash yang dipin;
validasi schema/kelas/environment sebelum inferensi. Hasil immutable memuat identitas
record/dataset, hash/versi model dan preprocessing, status/alasan serta skor kelas 1
yang belum dikalibrasi. Tidak ada cache identitas, koneksi atau skor global.
Rentang berasal dari booster yang hash-nya telah diverifikasi dan cocok dengan
X_train pada audit sebelumnya. Batas inklusif, tanpa clipping/imputasi.

- [x] Bekukan baseline berkas privat/terlindungi dan paket aplikasi; buat environment
  `venv/lightgbm_6fitur_integration` dengan paket aplikasi dan model yang dipin.
- [x] Tulis tes gagal: input valid/invalid, revisi jatuh tempo, batas rentang,
  artefak gagal, batch/snapshot dan hasil beridentitas. Implementasikan
  `src/services/model_inference.py` memakai model_features.py.
- [x] Uji regresi layanan pada delapan sampel raw Colab serta 742 fitur uji;
  bedakan parity estimator dan kebijakan abstain di luar rentang.
- [x] Periksa notebook dan raw historis lokal secara baca-saja; gunakan urutan
  sumber dan indeks split yang sudah dibuktikan hash, tanpa pencocokan heuristik.
- [x] Uji dependensi/BI tanpa database, kompilasi, integritas/ignore; dokumentasikan
  versi, cakupan bukti dan rencana penyambungan UI yang belum diaktifkan.

Tidak commit/push, tidak mengubah main .venv/dev.cmd/raw/model/ZIP, tidak membuka
koneksi produksi atau menghentikan proses pengguna. Eksekusi langsung dalam sesi
ini sesuai izin implementasi pengguna; tidak memerlukan checkpoint izin tambahan.

Hasil: 25 tes lulus dalam satu putaran pada venv integrasi; satu tes revisi
tanggal diperluas lalu dijalankan ulang terarah dan lulus. Satu tes baru penjaga
jumlah record sumber lulus setelah implementasi: total 26 tes unik secara kumulatif.
Kompilasi/pip check
lulus; 742 kelas dan skor sama tepat. Raw lokal menghasilkan kedua hash split
asli yang cocok untuk notebook maupun model_features, tanpa scoring raw.
Delapan pemeriksaan integritas lulus untuk 22 berkas dan paket/indeks/ignore.
Lingkungan utama diuji import/fallback BI tanpa library model, tetap tidak diubah.
Tidak ada penulisan DB/server/akun/kredensial baru atau pekerjaan cleanup tertunda.
Bukti privat di docs/screenshots/model-inference; batas dan langkah UI ada di
docs/MODEL_INFERENCE.md. Implementasi berhenti sebelum aktivasi dashboard.
