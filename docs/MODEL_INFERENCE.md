# Layanan inferensi LightGBM enam fitur — 8 November 2026

**Status terbaru:** layanan terpusat dan integrasi UI teruji; aktivasi lokal pada
`bi_bmt` melalui `.\dev` kini diizinkan pengguna dan aktif. Dua record produksi
diverifikasi baca-saja, tanpa penyimpanan skor atau scoring portofolio.
Lihat [MODEL_LOCAL_ACTIVATION.md](MODEL_LOCAL_ACTIVATION.md) untuk environment
utama, hasil pemeriksaan dan rollback; [MODEL_UI.md](MODEL_UI.md) untuk guard/UI.
BI tetap fokus utama. Skor kelas 1 adalah **keluaran model belum dikalibrasi**,
bukan probabilitas risiko tervalidasi atau keputusan pembiayaan.

## Environment integrasi terpisah

Riwayat tahap layanan: lokasi `venv/lightgbm_6fitur_integration/`, diabaikan Git.
Pada tahap tersebut `.venv` utama, `requirements.txt` dan `dev.cmd` tidak diubah.
Aktivasi utama sesudahnya didokumentasikan terpisah di atas. Paket aplikasi mengikuti snapshot
environment utama; paket model/transitif mengikuti audit yang sudah terverifikasi.
Semua versi dipin dalam `requirements/model-integration-lock.txt`, bukan instalasi
ulang semua paket ke aplikasi utama. Instalasi pip awal dalam sandbox gagal saat
ensurepip; pembuatan venv/pemasangan diulang dengan izin, tanpa mengganti versi.

| Komponen | Versi integrasi |
|---|---|
| Python | 3.13.9; ekspor 3.13.18, patch berbeda |
| Streamlit | 1.66.1 |
| LightGBM | 4.6.0 |
| scikit-learn | 1.6.1 |
| NumPy / Pandas | 2.4.6 / 2.2.3 |
| SciPy / joblib / xlrd | 1.16.3 / 1.6.0 / 2.0.2 |
| Argon2 / PyMySQL / Plotly | 25.1.0 / 1.2.3 / 7.1.0 |

`pip check` lulus. Dibanding utama, perubahan hanya pada environment integrasi:
NumPy 2.5.4 → 2.4.6, Pandas 3.0.6 → 2.2.3, python-dateutil 3.0.0 → 4.0.0,
tzdata 2026.5 → 2026.6, ditambah dependensi model yang diperlukan. Versi ini
dipilih dari environment ekspor/audit, bukan upgrade/downgrade diam-diam.
Environment tidak diklaim identik dengan Colab karena patch Python berbeda.

Dari root proyek, untuk menyiapkan ulang environment terpisah atau memeriksa:

```powershell
.\.venv\Scripts\python.exe -m venv venv/lightgbm_6fitur_integration
.\venv\lightgbm_6fitur_integration\Scripts\python.exe -m pip install -r requirements/model-integration-lock.txt
.\venv\lightgbm_6fitur_integration\Scripts\python.exe -m pip check
.\venv\lightgbm_6fitur_integration\Scripts\python.exe -m unittest tests.test_model_inference tests.test_model_integration tests.test_model_features -v
.\venv\lightgbm_6fitur_integration\Scripts\python.exe scripts/check_model_integration.py
```

Perintah terakhir hanya membaca artefak/ZIP dan raw historis untuk alignment;
tidak membuka database atau memberi skor pada raw lokal/portofolio aktif.

## Kontrak layanan dan identitas

Implementasi: `src/services/model_inference.py`, memakai kembali
`model_features.py`. Import modul tidak memuat estimator atau library model.
`LightGBMInference.load_default()` memuat hanya artefak lokal tepercaya.
SHA-256 model dipin di kode secara independen dari metadata, dan bytes yang
di-hash adalah bytes yang dimuat melalui BytesIO. Schema metadata, tujuh versi
paket model, Python major/minor, fitted state, urutan fitur, dtype, kelas [0,1],
kelas positif 1, objective binary, parameter dan jumlah tree diperiksa.
Jangan memasukkan path/joblib dari uploader atau input UI ke loader.

Panggilan internal setelah caller memperoleh satu snapshot yang diotorisasi:

```python
from src.services.model_inference import LightGBMInference, InferenceRecord

engine = LightGBMInference.load_default()
requests = [InferenceRecord(
    record_id=internal_record_id,
    dataset_id=published_dataset_id,
    values=verified_source_fields,
    maturity_revision_status="unknown",
)]
results = engine.predict(requests)
```

`verified_source_fields` memakai nama kolom sumber aktif: bi_jangka_waktu,
jml_pinjaman, bi_margin, tgl_realisasi, tgl_jatuh_tempo, dan status input bila ada.
Nominal awal digunakan, bukan outstanding. Mode historical hanya memetakan
bi_suku_bunga secara eksplisit; tidak ada fallback sumber aktif ke kamus.
Caller harus memberi ID internal, bukan rekening; model tidak menerima rekening
sebagai fitur. Satu batch hanya menerima satu dataset dan identitas record unik.
Urutan/jumlah hasil sama dengan input; input dan data sumber tidak diubah.

Hasil immutable memuat record_id, dataset_id, model_version (versi + SHA-256),
preprocessing_version, policy_version, status, reasons, limitations,
out_of_range_features, class_1_score dan predicted_class. `eligible` hanya true
pada status scored. Kelas memakai predict bawaan estimator, bukan threshold
operasional baru. Tidak ada hubungan ke NPF/kolektibilitas atau perubahan KPI.
Tidak ada cache skor, identitas, koneksi database, atau state pengguna global.
Instance menyimpan estimator dan rentang baca-saja, bukan hasil permintaan.

## Kebijakan awal (policy six-feature-abstention-v1-20261108)

| Status | Makna dan perilaku |
|---|---|
| scored | Input valid, dalam envelope training; skor kelas 1 belum dikalibrasi |
| invalid_input | NULL, tanggal ambigu/anomali, durasi/pembagi nonpositif, nonfinite, pecahan int64, identitas/snapshot salah; skor None |
| out_of_training_range | Minimal satu fitur di luar min/max X_train; daftar fitur dicatat, skor None |
| revised_maturity_unverified | Revisi diketahui tanpa tanggal awal terverifikasi; skor None |
| model_unavailable | Artefak/dependensi/schema/loading/prediksi gagal; skor None, tanpa detail rahasia |

Envelope berasal dari feature_infos booster yang SHA-nya dipin; audit sebelumnya
membuktikannya cocok dengan X_train, bukan seluruh historis pembanding. Batas
inklusif, tanpa clipping, toleransi tambahan, imputasi, scaling atau konversi
margin. Tenor 300 tidak dihapus: transformasi tetap mempertahankannya, kemudian
layanan menolak skor karena berada di luar envelope, tanpa mengubah data BI.

Status revisi unknown tetap dapat diuji dengan limitation
`maturity_revision_history_unknown`; tidak dianggap tanggal awal telah diverifikasi.
Untuk status revised, caller tepercaya harus menyediakan verified_original_maturity
yang benar-benar terverifikasi. Layanan memakai tanggal tersebut untuk fitur,
tanpa menimpa tanggal sumber. Input ineligible dari validasi tetap ditolak.
Field ini tidak boleh diisi dari asumsi/UI bebas hanya untuk meloloskan skor.
Riwayat revisi per record aktif tetap belum tersedia; konfirmasi umum definisi
dan satuan pengguna tidak membuktikan riwayat tersebut.

## Bukti regresi dan perluasan alignment raw lokal

- 26 tes pada environment integrasi lulus secara kumulatif: 12 kebijakan layanan,
  6 integrasi, dan 8 transformasi yang dijalankan ulang karena environment baru.
  Putaran awal 25 tes lulus; setelahnya hanya tes revisi tanggal yang diperluas
  dan tes baru penolakan jumlah sumber tidak cocok dijalankan terarah dan lulus.
- SHA model/split yang sudah selesai diaudit tidak diulang seluruhnya; loader
  operasional memeriksa artefak sebelum load, lalu batas inferensi diuji pada
  X_test bukti: **742/742 kelas cocok, selisih skor maksimum 0** (atol 1e-12).
- Delapan raw yang disertakan Colab tetap cakupan raw langsung dari ZIP; seluruh
  contoh cocok dan diberi skor oleh layanan dalam envelope. Jangan menyebut ZIP
  berisi raw lengkap 742 record.
- Notebook lokal `LightGBM_6_fitur.ipynb` (lampiran pengguna) dibaca, tidak
  dieksekusi. Raw lokal `data/raw/historis/SQLRESULT.XLS`, sheet SQLRESULT,
  SHA `ddcf0647dc2cead8a19c2878d2bcea9149ee2fc86d6cc3b288d16c364333df28`,
  tersedia dan dibaca sekali oleh script offline, tidak oleh UI/layanan inferensi.
- **Bukti tambahan sekarang:** urutan sumber 3.709 record dipertahankan,
  pengecualian satu tenor 300 dan reset indeks hanya direplikasi di memori untuk
  eksperimen 3.708 record. Membership dan urutan train/test diambil dari ZIP,
  bukan train_test_split baru atau pencocokan nominal/tanggal.
  Transformasi notebook dan model_features terhadap raw lokal menghasilkan
  hash CSV train 2.966/test 742 yang sama persis dengan metadata/manifest;
  semua fitur berselisih 0 dan label cocok. Ini memperluas bukti raw → fitur
  untuk sumber lokal yang selaras, termasuk seluruh 742 record uji tersebut.
  Hash X/y tidak membuktikan seluruh kolom raw identik dengan raw sesi Colab;
  raw langsung dari Colab tetap hanya delapan sampel. Tidak membuktikan semua
  format input di luar sumber ini atau raw aktif.
- Lineage: baris Excel = indeks read_excel asli + 2, header baris 1; reset hanya
  setelah pengecualian eksperimen. Record bernilai identik tidak dideduplikasi;
  indeks eksperimen/baris Excel bukan ID kontrak/nasabah.
- Semua 742 fitur uji diuji pada batas estimator privat `_scores`; kebijakan
  `predict` tetap dapat menolak record di luar envelope. Hasil estimator parity
  tidak berarti semua input uji/produksi layak diberi skor operasional.

Tidak mengeksekusi training, tuning atau split acak baru, dan tidak mengklaim
sesi Colab asli hidup. Model berasal dari artefak tersimpan dan proses pemulihan
split yang telah dibuktikan cocok melalui hash. Histori BI tetap 3.709 record.
Raw lokal hanya ditransformasi/di-hash pada tahap ini, tidak diprediksi.

## Batas dan penyambungan UI berikutnya

Catatan tahap layanan di bawah mendahului integrasi UI. Implementasi dan browser
sintetis lanjutan kini dicatat di MODEL_UI; tidak mengubah environment utama.

Environment gabungan telah diuji dengan import modul aplikasi, serialisasi
Pandas/Plotly, Argon2id dan KPI sintetis saat model tidak tersedia. Ini bukan
UAT/browser seluruh aplikasi; tidak ada perubahan halaman yang perlu inspeksi
visual pada tugas ini. `dev.cmd` tetap memakai environment utama tanpa scoring.

Tahap UI terpisah nantinya perlu: caller ber-guard executive, satu pembacaan
publikasi aktif, pemetaan field fakta/lineage ke DTO, limitation/status yang jelas,
dan pembatalan hasil bila versi/filter berubah. Loader dapat digunakan ulang
berdasarkan hash model/preprocessing; jangan cache role/identitas/hasil lintas user.
Lakukan tes aplikasi/akses dan freshness sebelum aktivasi. Penyimpanan skor tetap
memerlukan desain/izin terpisah; tidak ada migrasi dibuat sekarang.

Belum ada kalibrasi atau validasi temporal, sebagian metrik di bawah 0,70,
pengecualian tenor 300 pada pelatihan belum mempunyai alasan bisnis terkonfirmasi,
dan validasi entitas dibatasi ketiadaan ID kontrak/nasabah historis. Besarnya skor
bukan kepastian terlambat dan tidak menetapkan kesehatan BMT.

Bukti privat: `docs/screenshots/model-inference/` (integration.json,
local-alignment.json, tests-integration.log, environment.json, integrity-before/after.json).
Model, ZIP, venv, laporan privat tetap ignored Git; kode/tes/lock terpelihara.
Delapan pemeriksaan integritas lulus: SHA **22 berkas** terlindungi, daftar raw/model,
paket aplikasi, indeks Git, ignore/tracking privat dan kesesuaian dependency lock.
Database tidak diakses; fingerprint DB tidak dihitung ulang dan tidak diklaim
sebagai pemeriksaan baru. Tidak ada server, akun atau kredensial tes yang dibuat.
