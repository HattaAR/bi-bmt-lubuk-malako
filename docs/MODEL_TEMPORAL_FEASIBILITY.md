# Audit kelayakan data temporal/preventif — LightGBM enam fitur

19 November 2026. **Keputusan: belum layak menjalankan validasi temporal
pemeringkatan preventif menggunakan bukti lokal yang tersedia.** Ini keputusan
tentang kecukupan data/desain penelitian, bukan penilaian ulang akurasi model
atau kesimpulan bahwa model pasti tidak berguna.

Audit hanya membaca berkas lokal. Tidak membuka database, memuat estimator,
melakukan inferensi, membentuk cohort evaluasi baru, mengulang pengujian ranking,
training, tuning, split ulang, kalibrasi atau perubahan threshold. Dashboard,
konfigurasi aktivasi, model, sumber dan publikasi tidak diubah.

## Lima prasyarat

| Kebutuhan | Bukti yang ditemukan | Status | Dampak |
|---|---|---|---|
| **1. Tanggal observasi terkonfirmasi** | `1.XLS` berisi 427 record aktif, tanpa field tanggal posisi. Arsip lokal `data/snapshots/` dan `data/processed/` kosong. Bukti produksi tersimpan pada pekerjaan Jatuh Tempo tanggal 15 November menyatakan posisi NULL/status unknown. PRD dan dokumentasi sumber konsisten. Tanggal ekspor, unggah, publikasi maupun maksimum tanggal transaksi bukan konfirmasi posisi. | **Tidak tersedia** | Tidak dapat menentukan t0 atau mengukur status/fitur sebelum hasil. Bukti database saat ini tidak diperiksa ulang; kesimpulan terbatas pada berkas lokal dan hasil baca terdahulu yang tersimpan. Snapshot sintetis/demo tidak membuktikan observasi BMT nyata. |
| **2. Masih aktif, Lancar, tanpa tunggakan pokok, belum lewat jatuh tempo pada t0** | Sumber aktif menyediakan kolektibilitas, tunggakan pokok dan jatuh tempo tercatat. Namun t0 tidak terkonfirmasi dan tidak ditemukan arsip status per kontrak pada t0. Historis SQLRESULT berisi record selesai dan tidak memiliki kolom kolektibilitas. Empat file transaksi bukan snapshot status lengkap dan tidak membuktikan nihil tunggakan. | **Sebagian** | Kolom untuk pemeriksaan tersedia pada ekspor aktif, tetapi populasi preventif pada waktu observasi tidak dapat dibuktikan. Tidak menghitung calon cohort dari status akhir historis, nama file transaksi, atau ketiadaan transaksi. Nilai kosong bukan bukti Lancar/nihil tunggakan. |
| **3. Enam fitur diketahui saat observasi, termasuk jatuh tempo awal** | Tenor, nominal awal dan margin tersedia pada aktif; realisasi dan jatuh tempo tercatat dapat membentuk durasi serta dua rasio. Konfirmasi kesamaan makna/satuan pengguna 4 November tetap berlaku, bukan verifikasi independen. Bukti alignment/preprocessing terdahulu valid secara teknis. Pembaca aplikasi secara eksplisit mengembalikan riwayat revisi jatuh tempo unknown. Tidak ada arsip nilai/as-of, jatuh tempo awal per kontrak, waktu perubahan atau bukti tidak direvisi. SQLRESULT1 memiliki field rescheduling, tetapi bukan fakta aktif atau riwayat revisi yang dapat ditautkan secara sah. | **Sebagian** | Rumus dapat dibentuk dari ekspor sekarang, tetapi belum terbukti seluruh input sama dengan informasi yang diketahui pada t0. Tiga fitur turunan mewarisi ketidakpastian jatuh tempo. Keberadaan field rescheduling tidak membuktikan tanggal awal atau saat revisi. Dilarang menggunakan tanggal akhir/revisi kemudian seolah diketahui sejak observasi. |
| **4. Pengenal stabil dan hasil penyelesaian dengan follow-up memadai** | Aktif dan transaksi memiliki no_rekening; historis SQLRESULT tidak memiliki rekening/ID kontrak. Historis memiliki tanggal selesai tgl_akhir_trans, tetapi hasil itu belum dapat ditautkan dengan snapshot aktif. ID fakta, public code, nomor baris dan indeks eksperimen adalah identitas teknis, bukan bukti penghubung lintas sumber. Tidak ditemukan crosswalk resmi atau ledger hasil/follow-up cohort aktif. | **Sebagian** | Hasil selesai tersedia untuk record historis tersendiri, bukan untuk cohort preventif yang sama. Dibutuhkan ID kontrak stabil/pseudonim konsisten yang disediakan sumber berwenang. Tidak mencocokkan nominal, tenor, tanggal atau urutan baris. Kontrak belum selesai/hasil belum diketahui harus dicatat unknown/censored, bukan diberi label tepat waktu. |
| **5. Periode lebih baru dan independen dari pengembangan** | Metadata menyatakan stratified random 80/20, seed 42; notebook lokal enam fitur memuat train_test_split, bukan pemisahan waktu. Seluruh 3.708 record eksperimen sudah berada pada train 2.966/test 742. Penyelesaian train dan test sama-sama 2 Januari 2023–31 Juli 2026; 742/742 tanggal selesai test tidak lebih baru daripada maksimum train. Rentang realisasi/jatuh tempo juga tumpang tindih. Tidak ada arsip hasil aktual baru yang dapat ditautkan. | **Tidak tersedia** | Mengurutkan ulang atau mengambil potongan terbaru test lama tidak menghasilkan validasi temporal independen. Satu tenor 300 di luar eksperimen bukan cohort baru dan tetap dipertahankan pada BI. Tanggal ekspor model bukan bukti tanggal pembekuan pengembangan atau tersedianya semua label pada tanggal itu. |

## Bukti waktu dan batas interpretasi

Pemeriksaan tanggal **bukan** pengujian performa atau pemilihan periode terbaik:

- Train: realisasi **18 Mei 2020–17 Juli 2026**, jatuh tempo tercatat
  **17 Oktober 2022–18 April 2031**, selesai **2 Januari 2023–31 Juli 2026**.
- Test: realisasi **4 Agustus 2020–9 Juni 2026**, jatuh tempo tercatat
  **12 Oktober 2022–21 Agustus 2028**, selesai **2 Januari 2023–31 Juli 2026**.
- Rentang ketiga jenis tanggal saling tumpang tindih. Jatuh tempo masa depan
  pada kontrak yang telah selesai dapat berkaitan dengan pelunasan sebelum
  jatuh tempo; tanggal tersebut **bukan observasi masa depan atau outcome baru**.
- Tidak ada record eksperimen yang belum pernah masuk train/test. Seluruh
  3.709 record historis dashboard tetap utuh; satu pengecualian tenor 300 hanya
  merefleksikan eksperimen lama, bukan perubahan populasi BI.
- 44 kelompok bernilai identik telah dikonfirmasi BMT sebagai pembiayaan
  berbeda. Tidak melakukan deduplikasi; konfirmasi tersebut tidak menciptakan
  kunci kontrak lintas sumber atau membuktikan independensi entitas.

Rentang tanggal diperoleh dari raw lokal yang hash-nya masih sama dengan
pemeriksaan alignment sebelumnya. Membership/urutan split berasal dari ZIP
terverifikasi, bukan split baru atau pencocokan heuristik. Bukti sebelumnya
`model-inference/integration.json` mengikat raw serta hash CSV train/test ke
artefak yang sama; pemeriksaan parity/fitur/inferensi tidak diulang. Audit ini
hanya memetakan membership eksperimen yang sudah sah ke atribut tanggal sumber
di memori. Tidak menjadikan indeks eksperimen sebagai ID kontrak.

## Klarifikasi periode laporan dan lingkup TA — 22 November 2026

Menurut keterangan pengguna, laporan pembiayaan aktif menggambarkan kondisi
pada periode **Juli 2026**. Tanggal posisi persis belum dikonfirmasi.
**31 Juli 2026** adalah tanggal penyelesaian terakhir pada data historis yang
digunakan dalam split model. Bulan laporan aktif dan tanggal penyelesaian
historis berasal dari dua sumber dengan acuan waktu berbeda.

Lingkup TA saat ini mencakup evaluasi LightGBM enam fitur pada data historis
pembiayaan selesai. Evaluasi klasifikasi dan eksplorasi pemeringkatan telah
dilakukan. Validasi temporal preventif pada pembiayaan aktif belum dapat
dilakukan karena bukti penghubung kontrak, riwayat jatuh tempo, dan hasil
tindak lanjut yang memadai **belum tersedia untuk penelitian**.

### Bab I — Batasan masalah

Penelitian ini membatasi evaluasi model LightGBM enam fitur pada data historis
pembiayaan yang telah selesai. Berdasarkan keterangan pengguna, laporan
pembiayaan aktif menggambarkan kondisi pada periode Juli 2026 dengan tanggal
posisi persis yang belum dikonfirmasi. Validasi temporal model untuk
pemeringkatan pemeriksaan preventif pada pembiayaan aktif berada di luar
lingkup tugas akhir ini karena bukti penghubung kontrak antara data aktif dan
hasil penyelesaian, riwayat jatuh tempo, serta hasil tindak lanjut yang memadai
belum tersedia untuk penelitian.

### Bab III — Evaluasi model

Model LightGBM enam fitur dievaluasi menggunakan data historis pembiayaan
selesai dengan pembagian data latih dan data uji secara acak berstrata 80/20.
Target klasifikasi adalah penyelesaian setelah jatuh tempo awal kontrak.
Evaluasi klasifikasi menggunakan accuracy, precision, recall, F1, dan ROC-AUC,
serta matriks konfusi. Eksplorasi pemeringkatan menggunakan skor model pada
data uji yang sama untuk menilai konsentrasi kasus terlambat pada 5%, 10%, dan
20% record dengan skor tertinggi. Hasil tersebut berlaku untuk evaluasi pada
data historis yang digunakan dalam penelitian. Validasi temporal preventif
pada pembiayaan aktif memerlukan bukti penghubung kontrak, riwayat jatuh tempo,
dan hasil tindak lanjut yang memadai, yang belum tersedia untuk penelitian.

## Bukti minimum yang masih kurang

1. **Snapshot t0 nyata yang dikonfirmasi BMT**, beserta cakupan, tanggal posisi,
   sumber dan arsip tidak berubah. Tanggal harus berasal dari metadata resmi,
   bukan hasil perkiraan terhadap isi sumber.
2. **Status saat t0 per kontrak:** aktif, kolektibilitas, tunggakan pokok dan
   jatuh tempo pada t0. Penerapan syarat belum lewat jatuh tempo memakai
   tanggal kontrak yang berlaku saat t0; tanggal sama dengan t0 dibedakan
   secara eksplisit dalam protokol. Aturan inklusi harus dibekukan sebelum
   melihat hasil. NULL/anomali dicatat, tidak diasumsikan memenuhi syarat.
3. **Input model as-of t0**, nominal awal (bukan outstanding), tenor/satuan
   tercatat, margin, realisasi, jatuh tempo awal dan riwayat revisi lengkap
   dengan waktu efektif. Bila BMT menjamin sebagian kontrak tidak pernah
   direvisi, jaminan harus dapat ditelusuri per kontrak, bukan konfirmasi umum
   definisi tanggal. Konfirmasi satuan yang sudah diberikan tidak diminta ulang.
4. **Kunci kontrak stabil yang sah**, boleh pseudonim, pada snapshot dan catatan
   penyelesaian/follow-up; termasuk aturan perpanjangan, pembaruan atau
   penggunaan ulang rekening. Mapping privat tetap di BMT; peneliti tidak
   membutuhkan nama nasabah/rekening asli dalam laporan.
5. **Outcome dan kalender tindak lanjut**, tanggal selesai yang diverifikasi,
   tanggal akhir pengamatan, status belum selesai/hilang follow-up, serta
   jatuh tempo awal yang menjadi acuan label. Label 0 hanya untuk penyelesaian
   teramati sebelum/tepat jatuh tempo awal, label 1 untuk penyelesaian teramati
   sesudahnya. Record yang belum memiliki outcome tidak diam-diam menjadi 0
   atau dibuang. Follow-up harus memadai; censoring dan penyebut dilaporkan.
6. **Periode observasi baru serta daftar data pengembangan yang dibekukan**, di
   luar seluruh data yang dipakai mengembangkan/memilih model dan test yang
   telah diperiksa berulang. Tetapkan batas waktu ketersediaan label training,
   versi model/preprocessing/policy, potensi entitas berulang dan protokol
   sebelum outcome evaluasi dilihat. Cutoff ekspor 3 November saja tidak cukup.

## Pertanyaan singkat untuk BMT

1. Apakah tersedia arsip pembiayaan aktif dengan **tanggal posisi resmi**, yang
   menyimpan kolektibilitas dan tunggakan saat itu? Jika ada, periode apa saja?
2. Dapatkah BMT menyediakan **kode kontrak anonim yang sama** pada arsip aktif
   dan penyelesaian, serta menjelaskan apakah rekening dipakai ulang/diganti?
3. Adakah **jatuh tempo awal dan log revisi bertanggal efektif** per kontrak,
   atau bukti per kontrak bahwa tidak pernah direvisi?
4. Adakah hasil penyelesaian/follow-up untuk cohort dan periode baru yang
   belum dipakai penelitian, termasuk kontrak belum selesai serta tanggal
   akhir pengamatannya?
5. Jika perlu pengamatan baru, kapan snapshot resmi dapat dimulai dan berapa
   **kapasitas pemeriksaan nyata per periode**? Cakupan 5/10/20% dari eksplorasi
   belum merupakan kapasitas yang disepakati atau rekomendasi operasional.

Pertanyaan ini disiapkan untuk bimbingan/BMT; audit tidak menghubungi pihak lain.

## Jika arsip lama tidak tersedia: pengamatan prospektif

Usulkan pengumpulan observasional mulai tanggal posisi baru yang dikonfirmasi
BMT **setelah protokol dan model dibekukan**, tanpa mengubah tindakan petugas,
prioritas, akad atau dashboard. Tanggal mulai, cakupan, interval arsip dan lama
follow-up harus disepakati; audit ini tidak menetapkan tanggal/kapasitas baru.

Arsipkan snapshot t0, kunci anonim stabil, status kelayakan dan enam input as-of
beserta bukti jatuh tempo awal/revisi. Ikuti **seluruh** anggota cohort, termasuk
yang belum selesai; simpan tanggal akhir observasi dan perubahan yang terjadi
setelah t0 secara terpisah. Jangan memakai perubahan tersebut untuk memperbarui
fitur t0. Pertahankan prosedur pelayanan petugas; bila kelak evaluasi model
diizinkan, hasil penelitian tidak digunakan untuk mengubah tindak lanjut selama
fase observasional tersebut. Tidak ada scoring pada tahap audit ini.

Pengamatan demikian baru menyediakan dasar evaluasi pemeringkatan pada populasi
yang dimaksud, **bukan** bukti dampak kausal/keberhasilan penagihan. Protokol
kapasitas, pembanding yang hanya memakai informasi t0, ties, censoring dan metrik
harus ditetapkan melalui tugas berikutnya sebelum pengujian. Belum mengusulkan
cutoff evaluasi dari test lama atau menjalankan pembanding/validasi sekarang.

Target model tetap penyelesaian setelah jatuh tempo awal kontrak, bukan tunggakan
bulan depan. Skor belum dikalibrasi. Hasil eksplorasi ranking pertama tidak
membuktikan manfaat pada aktif Lancar/tanpa tunggakan, tidak menggantikan target
metrik klasifikasi penelitian dan tidak menjadi persetujuan produksi.

## Sumber dan reproduksi audit

- [Eksplorasi ranking pertama](MODEL_RANKING_EXPLORATION.md) dan
  [verifikasi split](MODEL_COLAB_VERIFICATION.md).
- [Kesiapan model](MODEL_READINESS.md), [layanan dan alignment raw](MODEL_INFERENCE.md),
  `src/services/model_features.py`, `src/database/model_input.py` (dibaca saja).
- [PRD](../PRD.md), [arsitektur](DATA_ARCHITECTURE.md),
  [ETL aktif](ETL_ACTIVE.md), [kesiapan historis](HISTORICAL_READINESS.md),
  [publikasi historis](HISTORICAL_PRODUCTION_PUBLICATION.md),
  [riwayat/tren](HISTORY_TRENDS.md), [tanggal posisi](MATURITY.md).
- Tujuh XLS lokal pada `data/raw/`; model dan metadata serta ZIP evidence privat
  pada `models/lightgbm_6fitur/`; notebook lampiran `LightGBM_6_fitur.ipynb`
  dibaca sebagai JSON untuk identifikasi pemisahan, **tidak dieksekusi**.
- [Bukti agregat audit](analysis/model-temporal-feasibility/local-evidence.json)
  menyimpan inventaris kolom relevan, hitungan, rentang tanggal, provenance dan
  hash input. Tidak menyimpan rekening, nama, indeks, baris sumber, fitur/label/
  skor individual, atau mapping kontrak. Metadata skema bukan data individu.

Dokumen lama memakai istilah jatuh tempo "awal" untuk rumus label. Metadata
sumber hanya menyediakan `tgl_jatuh_tempo`; konfirmasi pengguna atas kesamaan
definisi/satuan **tidak** membuktikan sejarah revisi per kontrak. Audit tidak
mengganti definisi target, tetapi mencatat kekurangan bukti as-of tersebut.
Sebagian dokumen model menyimpan riwayat status integrasi yang berbeda tanggal;
audit ini tidak mengaktifkan/menonaktifkan layanan atau menyimpulkan status
operasional dari paragraf audit lama. Bukti tanggal posisi produksi tersimpan
dibedakan dari keadaan database terkini yang tidak diakses.

```powershell
.\venv\lightgbm_6fitur_integration\Scripts\python.exe scripts/audit_model_temporal_feasibility.py
```

Perintah audit lokal menghasilkan agregat, exit code 0. Pemeriksaan mencakup
hash input terhadap bukti alignment terdahulu, ukuran/keutuhan membership split,
urutan tanggal, inventaris arsip dan kesamaan hash berkas yang dibaca sebelum/
sesudah serta staging. Tidak mengulang tes ranking, metrik, audit estimator atau
parity. Tidak melakukan inspeksi browser karena UI tidak diubah. Tidak membuat
akun, kredensial, database atau proses server; tidak ada cleanup server pengguna.

Pemeriksaan penutupan juga **lulus, exit code 0**: kelima kebutuhan ada pada satu
tabel; semua batas tanggal laporan cocok dengan JSON; struktur/isi keluaran
hanya agregat; seluruh input baca tetap sama. Hasil ranking pertama tidak
berubah dibanding hash penutupannya. Sebanyak **155 berkas terlindungi serta
staging** tetap cocok dengan baseline awal ranking yang sudah tersedia, bukan
baseline baru yang dibuat sesudah pekerjaan. Bukti pemeriksaan tersimpan pada
[checks.json](analysis/model-temporal-feasibility/checks.json). Ini bukan
pemeriksaan database terbaru; tidak ada koneksi database pada audit ini.

**Berhenti pada audit kelayakan. Validasi temporal/preventif belum dijalankan.**
