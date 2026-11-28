# Jatuh Tempo Pembiayaan — tahap ketiga

Implementasi 15 November 2026, URL `/jatuh-tempo`, role executive.
Pertanyaan keputusan: **Pembiayaan mana yang segera atau sudah melewati jatuh
tempo kontrak dan masih memiliki sisa pokok?** Hasil membantu memilih kontrak
untuk pemeriksaan/pengingat, bukan keputusan penagihan/penyaluran otomatis.

## Sumber, waktu dan cakupan

Pembaca `src/database/maturity.py:get_maturity` memakai current_publications aktif
sekali dalam transaksi READ ONLY / REPEATABLE READ. Kamus harus sesuai versi
referensi publikasi. Semua komponen memakai marketing/sektor yang sama;
tidak membaca Excel, menjalankan ETL/model, atau menggabungkan beberapa posisi.
Tidak ada perubahan skema atau backfill angsuran.

Tanggal acuan hanya `position_date` berstatus `confirmed` dan bertipe tanggal
valid. Jika belum terkonfirmasi, status `position_unconfirmed`, kelompok/KPI
waktu belum dihitung (`—`, bukan nol) dan grafik/aksi kelompok tidak ditampilkan.
Tidak menggunakan tanggal hari ini, ekspor, unggah, publikasi atau transaksi.
Belum ada publikasi ditampilkan sebagai keadaan belum tersedia.

Tanggal jatuh tempo adalah **tanggal kontrak tercatat**, bukan klaim tanggal
awal yang belum direvisi. Selisih ini bukan umur tunggakan angsuran dan tidak
mengubah kolektibilitas sumber. Tidak ada skor, rekomendasi atau batas sehat/aman.

Definisi `delta = jatuh_tempo − tanggal_posisi`, dalam hari kalender:

| Kelompok utama | Delta |
|---|---|
| Sudah lewat jatuh tempo | < 0 |
| Tepat pada tanggal posisi | 0 |
| Akan jatuh tempo 1–30 hari | 1 sampai 30 |
| Akan jatuh tempo 31–60 hari | 31 sampai 60 |
| Akan jatuh tempo 61–90 hari | 61 sampai 90 |
| Lebih dari 90 hari | > 90 |

Subset sudah lewat menggunakan `hari_lewat = −delta`: 1–30, 31–60, 61–90,
91–180, 181–365, >365. Batas inklusif dan tidak tumpang tindih.
Aturan kalender murni dan pembangun predicate SQL berada bersama pada
`src/services/maturity.py`; Pemantauan memakai rentang yang sama.

Analisis utama hanya outstanding Decimal positif yang valid. Rekonsiliasi
membagi setiap record sumber tepat sekali, dengan urutan pemeriksaan:

1. Outstanding kosong/tidak valid (termasuk negatif, nonfinite, float/teks atau
   presisi bukan nominal dua desimal) → tidak dianalisis, nominal tidak diimputasi.
2. Outstanding nol → di luar cakupan utama; tidak memerlukan klasifikasi tanggal.
3. Outstanding positif tetapi tanggal jatuh tempo/realisasi tidak tersedia atau
   tidak valid, atau jatuh tempo sebelum realisasi → pengecualian tanggal.
   Realisasi diperlukan untuk memeriksa konsistensi urutan tanggal.
4. Sisanya masuk tepat satu kelompok utama; kelompok lewat masuk tepat satu
   subset lama lewat. UNKNOWN tetap dihitung sebagai kategori tidak dikenali.

`source_records = analyzed_records + zero_outstanding_records +
invalid_outstanding_records + excluded_date_records`.
Outstanding positif yang diketahui = outstanding seluruh kelompok utama +
outstanding pengecualian tanggal. Outstanding tak valid tidak dianggap nol
atau dimasukkan diam-diam sebagai total lengkap. Subtotal aging harus sama
dengan kelompok sudah lewat, baik jumlah maupun nominal.

## Tampilan dan tautan

Mengikuti gaya putih–teal, Inter lokal, sidebar dan kontrol existing sebagai
referensi desain UI; tidak ada pasangan gambar/HTML khusus Jatuh Tempo yang
ditemukan di folder referensi. CSS khusus halaman dibatasi pada marker maturity.

- Konteks nama laporan dan tanggal posisi yang jujur.
- Tiga KPI: sudah lewat, tepat pada posisi, dan 1–30 hari; masing-masing jumlah
  kontrak dan outstanding. Kelompok lain tersedia di grafik.
- Kolom sisa pokok berurutan dari sudah lewat jatuh tempo hingga lebih dari
  90 hari. Kelompok tepat pada tanggal laporan ditampilkan bila berisi kontrak.
  Tinggi kolom memakai skala rupiah dari nol. Jumlah kontrak dan nominal ringkas
  terlihat pada setiap kolom, dengan nilai lengkap di tooltip. Pada layar
  sempit, grafik dapat digeser di dalam panel.
- Batang bertumpuk kolektibilitas per kelompok lama lewat: **nominal outstanding**,
  skala rupiah yang sama antarkelompok, bukan 100% dengan panjang yang sama.
  Tooltip persentase memakai outstanding kelompok tersebut sebagai penyebut,
  serta menampilkan jumlah kontrak/nominal. Kategori nol tidak diberi lebar palsu.
- Rekonsiliasi dan pengecualian eksplisit. Tidak ada tabel operasional duplikat.
- Pilih salah satu dari enam kelompok utama/enam subset aging lalu buka
  Pemantauan. Kelompok kosong tidak memiliki aksi aktif.

Tautan membawa kedua ID dimensi, kode kelompok dan ID publikasi, menggunakan
tab **Semua Pembiayaan**, termasuk kontrak Lancar tanpa tunggakan apabila sesuai
kelompok tanggal. Tidak mengubah aturan Perlu Ditinjau. Predicate diterapkan
sebelum agregasi, sort dan LIMIT/OFFSET. Filter aktif tampil beserta tanggal
posisi; Reset menghapus kelompok dan pengikatan publikasi. Tautan dari Ringkasan
tetap menghapus cakupan jatuh tempo lama melalui reset existing.

Publikasi berbeda → `stale_scope`, daftar lama tidak ditampilkan. Posisi tidak
terkonfirmasi pada scope terkait → `position_unconfirmed`, ukuran tidak tersedia
dan tabel tidak ditampilkan. Hard refresh membentuk sesi Streamlit baru sehingga
filter nonpersisten dapat dibatalkan; identitas dipulihkan middleware resmi.

Bug yang ditemukan lewat browser: callback tombol semula menangkap kelompok
dari render sebelum selectbox berubah. Callback kini membaca pilihan terbaru
dari state widget pada saat tindakan; publikasi dan dimensi tetap berasal dari
snapshot terkait. Tidak ada sleep/retry aplikasi atau perubahan autentikasi.

## Verifikasi aktual

[Bukti Gelombang B](screenshots/viz-final-wave-b/verifikasi-browser.json)
memuat pemeriksaan tinggi kolom, label, reflow, dan cakupan Semua Pembiayaan.

Data seluruhnya sintetis, database `bi_bmt_test_*` baru; aplikasi asli memakai
`scripts.run_dashboard.create_app` dan middleware cookie yang sama dengan `.\dev`,
pada port tes 50077. Tidak menggunakan login bypass. Sumber produksi hanya dibaca.

Fixture tanggal posisi **1 Maret 2024**:

| Kelompok | Kontrak | Outstanding |
|---|---:|---:|
| Sudah lewat | 11 | Rp1.100,00 |
| Tepat pada posisi | 1 | Rp100,00 |
| 1–30 hari mendatang | 2 | Rp200,00 |
| 31–60 hari mendatang | 2 | Rp200,00 |
| 61–90 hari mendatang | 2 | Rp200,00 |
| >90 hari mendatang | 1 | Rp100,00 |
| Total dianalisis | 19 | Rp1.900,00 |

Cakupan sumber 22 = 19 dianalisis + 2 pengecualian tanggal + 1 outstanding nol.
Outstanding positif diketahui Rp2.100,00, termasuk Rp200,00 pengecualian tanggal.
Tidak ada nominal invalid pada fixture database; NULL/negatif/nonfinite/tipe
tidak valid diuji pada agregator murni. Skema/validator existing mencegah nominal
demikian dipublikasikan lewat alur normal; tidak dilonggarkan untuk pengujian.

Tes terarah (laporan runner berada di
`docs/screenshots/portfolio-summary/maturity-stage3-*.json`):

- `service`: lima kasus awal klasifikasi batas, rekonsiliasi, SQL drilldown semua
  kelompok/pagination dan snapshot/guard lulus.
- `ui-fixed`: kasus drilldown/filter/reset Ringkasan dan empat tes struktur/import/
  URL/guard lulus. Adapter state AppTest sebelumnya diperbaiki agar memakai dict
  saat memanggil callback langsung; aplikasi tidak diubah untuk menutupi masalah tes.
- `ui`: presentasi posisi unknown/zero lulus; kegagalan UI lama digantikan bukti
  `ui-fixed` dan `selection-green`.
- `regression`: tiga kasus Pemantauan (OR, filter, pagination), detail/simulasi
  tanpa model, dan pencabutan role lulus. Kesalahan nama kelas Ringkasan pada
  perintah tersebut digantikan lima kasus `summary-regression` yang lulus.
- `unconfirmed-green`: pembaca scope tanpa tanggal mengembalikan None, bukan nol;
  versi lama ditolak dan pointer dibaca sekali. Menggantikan uji red yang gagal.
- `edge-final`: tambahan nominal invalid, semua kelompok kosong/satu record,
  belum ada publikasi dan gangguan DB dengan pesan aman lulus.
- `selection-green`: pemilihan kelompok terbaru dibuktikan setelah bug callback
  ditemukan dan direproduksi melalui tes red. Pengulangan bukan tes unik tambahan.

Browser `browser/final/browser.json` lulus untuk filter gabungan, hasil kosong,
reset, kecocokan kode/nominal kelompok ke Pemantauan, pagination 11 kontrak menjadi
10+1, pergantian pointer pada rerun, refresh, posisi unknown, regresi Ringkasan,
admin ditolak, serta logout/login executive→admin→executive.

`browser/final/visual-final.json` memeriksa kode akhir, caption pengecualian,
dan kelompok **Lewat 91–180 hari → dua kontrak** setelah koreksi callback.
Ketiga viewport diperiksa: 1366×768, 1440×900, 982×776 DPR 1,25. Tidak ada
overflow horizontal halaman; dua grafik berdampingan pada desktop lebar dan
menjadi satu kolom pada 982. Tooltip memuat kontrak/nominal, Inter lokal digunakan,
fokus keyboard terukur 2px teal. Screenshot dipelajari secara visual, bukan
hanya memeriksa keberadaan DOM.

Screenshot sintetis:

- [Desktop](screenshots/maturity-stage3/browser/final/maturity-1440.png)
- [982 CSS px](screenshots/maturity-stage3/browser/final/maturity-982.png)
- [Pengecualian dan aksi](screenshots/maturity-stage3/browser/final/maturity-bottom-982.png)
- [Kelompok di Pemantauan](screenshots/maturity-stage3/browser/final/aging-drilldown.png)
- [Posisi belum dikonfirmasi](screenshots/maturity-stage3/browser/final/position-unknown.png)

## Produksi, batas dan peninjauan

Pemeriksaan produksi baca-saja pada awal tugas: publikasi aktif 1 / dataset 34 /
kamus 33, tanggal posisi NULL/unknown. ID tersebut adalah hasil pemeriksaan,
bukan hardcode implementasi. Halaman produksi menampilkan penjelasan, KPI `—`
dan tautan Ringkasan; tidak ada grafik/angka waktu yang dikarang. Tanggal produksi
tidak diubah untuk mengaktifkan analisis. Tidak ada migrasi/backfill angsuran.

Jalankan `.\dev` dari root, login pimpinan, pilih **Jatuh Tempo Pembiayaan**
atau `/jatuh-tempo`. Bila server runtime masih memuat kode lama, pengguna dapat
Ctrl+C lalu `.\dev` kembali. Tugas ini tidak menghentikan server pengguna.

Tidak ada browser dengan akun produksi; inspeksi UI memakai akun/data sintetis.
Pemetaan periode angsuran, riwayat revisi jatuh tempo, pengiriman pengingat,
dan keputusan bisnis otomatis tidak diklaim tersedia. Tidak ada audit model,
training, fitur tren, ekspor atau perubahan halaman tahap berikutnya.

Hasil integritas dan cleanup disimpan di `docs/screenshots/maturity-stage3/`.
Bandingkan `integrity-after.json` terhadap **baseline awal** `integrity-before.json`;
laporan cleanup mencatat akun sementara dan penutupan hanya server fixture.

## Penutupan lanjutan — 16 November 2026

Kode layanan/halaman terakhir mendahului bukti tes/browser yang relevan.
Hasil lama di atas diperiksa kembali dari JSON tersimpan, termasuk `selection-green`
dan `visual-final`; tes berulang tidak dihitung sebagai kasus unik tambahan.
Tidak ada implementasi baru atau pengulangan suite/browser penuh pada penutupan ini.

Pemeriksaan baru tersimpan pada `closure-verification.json`:

- Fingerprint seluruh skema/isi bi_bmt tetap cocok dengan baseline awal 15 November.
  Tanggal posisi aktif masih NULL/unknown; tidak ada migrasi/backfill/publikasi.
- Hash 19 berkas terlindungi dan isi staging Git tetap cocok baseline awal.
- Tiga akun browser dan akun pada 12 database unit-test milik tugas sudah
  nonaktif/tanpa hash password sementara. File kredensial sementara telah dihapus.
  Database/bukti dan akun demo tidak dihapus atau diubah.
- Port fixture 50077 sudah tutup; tidak ada proses tugas tersebut yang perlu
  dihentikan. Server pengguna tidak dihentikan.
- Kompilasi ulang 15 berkas Python dan `git diff --check` lulus.
  Peringatan normalisasi LF/CRLF bukan kegagalan pemeriksaan whitespace.

Checklist tahap ketiga selesai dan halaman siap ditinjau. Inspeksi browser
produksi tidak dilakukan; bukti visual menggunakan data sintetis. Produksi tetap
tidak menampilkan analisis waktu selama tanggal posisi belum terkonfirmasi.
