# Pemantauan Pembiayaan

**Tautan tahap keempat (16 November 2026):** Konsentrasi membawa dimensi
sektor/tenor tercatat/nominal awal, key kelompok kanonis, filter marketing
dan sektor asal, serta ID publikasi. Kelompok diterapkan sebelum ringkasan,
pengurutan, dan pagination pada tab Semua Pembiayaan. Filter aktif terlihat;
Reset menghapus kelompok dan publikasi terkait. Publikasi berubah menolak
cakupan lama. Sektor tanpa nama tetap ditelusuri lewat ID, dengan label
Tidak diketahui. Aturan Perlu Ditinjau dan tautan Ringkasan/Jatuh Tempo tidak
berubah. Definisi kelompok/rasio dan bukti: [CONCENTRATION.md](CONCENTRATION.md).

**Tautan tahap keempat:** Konsentrasi membawa `concentration_dimension` dan
`concentration_group`, marketing/sektor sumber serta ID publikasi. Sektor memakai
ID dimensi (termasuk yang namanya tidak tersedia), tenor kombinasi nilai/kode
tercatat tanpa konversi, dan nominal batas awal yang terdokumentasi. Predicate
berparameter diterapkan sebelum ringkasan seluruh cakupan dan pagination.
Tab awal Semua Pembiayaan; aturan Perlu Ditinjau tidak berubah. Caption filter
aktif menjelaskan kelompok; reset menghapus kelompok dan ikatan publikasi.
Publikasi lama ditolak sebagai stale_scope. Tautan Ringkasan/Jatuh Tempo tetap
membersihkan konteks kelompok lain. Lihat [CONCENTRATION.md](CONCENTRATION.md).

**Tautan tahap ketiga:** kelompok dari Jatuh Tempo Pembiayaan membawa filter
`maturity_group`, kedua dimensi dan ID publikasi. Predicate kalender/outstanding
positif diterapkan sebelum ringkasan dan pagination. Tab awal Semua Pembiayaan;
aturan Perlu Ditinjau tetap sama. Filter aktif/posisi terlihat, Reset menghapusnya,
dan publikasi berbeda menolak cakupan lama. Lihat [MATURITY.md](MATURITY.md).

## Keputusan tahap kedua — 15 November 2026

Pertanyaan keputusan: **Pembiayaan mana yang perlu ditindaklanjuti, dan apa alasannya?**
URL tetap `/pemantauan`. Perlu Ditinjau tetap memakai tunggakan pokok > 0
**ATAU** kolektibilitas KL/D/M; satu record hanya sekali. Lancar dengan
tunggakan tetap masuk. Pencarian, dimensi marketing/sektor, reset, pengurutan,
pagination, ringkasan seluruh hasil dan tiga cakupan tautan Ringkasan dipertahankan.

Detail membaca ulang publikasi dan guard executive pada rerun/tindakan.
Identitas anonim, nominal awal, outstanding, tunggakan, sisa margin, kode periode
dan tanggal valid dipisahkan. Tooltip membedakan nominal awal/outstanding,
tunggakan yang sudah termasuk outstanding, jatuh tempo kontrak/angsuran,
serta sisa margin sesuai sumber. Nilai kosong ditampilkan `—`.

### Angsuran pokok sumber

Audit baca-saja `data/raw/aktif/1.XLS`, sheet `SQLRESULT`: 427 baris,
`angsuran_pokok` positif 426 dan nol 1. `jml_angsuran_per_bulan` nol pada
seluruh baris; kode `satuan_waktu_angsuran` B=385 dan M=42. Ini hitungan kode,
**bukan bukti pemetaan bulan/minggu**. Pemetaan resmi belum tersedia.

Angsuran bukan nominal awal/tenor dan belum termasuk margin. UI tidak membaca
Excel dan tidak menaksir bulan menunggak. Fakta produksi belum menyimpan
angsuran, sehingga detail produksi tetap `—`. Pembaca resmi
`src/database/monitoring.py` memeriksa kolom opsional secara baca-saja dan
memakai NULL jika kolom tidak ada; membuka halaman tidak menjalankan migrasi.

Ekstensi yang disiapkan: `source_installment_principal DECIMAL(20,2) NULL`,
melalui `src/database/installment_schema.py:apply_installment_schema`.
ETL memetakan **angsuran_pokok asli**, membedakan positif/nol/NULL;
nilai tidak valid menjadi NULL disertai warning tersimpan, tanpa mengubah
nominal KPI atau kelayakan model. Pada skema lama, pemuatan tetap kompatibel
dan mencatat `INSTALLMENT_STORAGE_UNAVAILABLE` bila sumber memiliki angsuran.
Identitas ekstraksi mencakup versi pembacaan atribut opsional; lineage file,
sheet dan baris tetap disimpan. Rekonsiliasi memeriksa atribut jika kolom ada.

**Diterapkan ke `bi_bmt` (13 Desember 2026)** melalui `apply_installment_schema` secara non-destruktif tanpa backfill baris publikasi lama. Langkah operator untuk memuat kandidat baru yang menyimpan angsuran:

1. Backup privat dan tinjau/aplikasikan fungsi ekstensi skema di atas.
   DDL MySQL melakukan autocommit; fungsi tidak melakukan backfill.
2. Siapkan kandidat baru melalui ETL resmi; jangan UPDATE fakta terpublikasi.
   Ulangi load kandidat dengan identitas sama untuk memeriksa idempotensi.
   Jika kandidat dengan identitas ekstraksi yang sama pernah dimuat pada skema
   lama, setelah ekstensi rekonsiliasi akan menolak reuse yang kehilangan
   angsuran; gunakan versi mapping baru yang dicatat (`--mapping-version` pada
   CLI `src.etl.load_active`), bukan menimpa fakta lama.
3. Tinjau rekonsiliasi, warning, preview dan izin publikasi secara terpisah.
   Tambahan kolom saja tidak membuat angsuran versi publikasi lama tersedia.

### Simulasi dalam detail dan model

Expander **Simulasi pokok** memakai mesin `src/services/simulation.py` yang sama.
Pengguna harus memilih **Bulanan — asumsi skenario** dan tanggal pembayaran
pertama; kode B/M tidak diterjemahkan. Outstanding menjadi pokok skenario,
bukan nominal awal atau angsuran sumber. Reguler dibulatkan turun ke Rp0,01,
pembayaran terakhir menampung sisa; total persis pokok dan saldo akhir nol.
Alternatif dan tabel jadwal memakai keluaran mesin yang sama. Bukan jadwal resmi,
perubahan akad, angsuran total, atau penilaian kemampuan bayar.

Hasil sesi diikat kode record, dataset/publikasi, outstanding, satuan skenario,
jumlah bulan dan tanggal. Perubahan konteks/input membatalkan hasil. Guard dan
pointer diperiksa lagi sebelum hasil dikembalikan. Menutup detail mempertahankan
filter/pencarian/urutan/halaman daftar; logout membersihkan state.
Menu Simulasi Jadwal dihapus. Bookmark `/simulasi-jadwal` tetap didaftarkan
sebagai alias dengan guard resmi menuju Pemantauan untuk memilih kontrak.

Panel model tidak ditampilkan dan **inferensi tidak dipanggil** oleh detail
operasional. Layanan, artefak, tes dan evaluasi penelitian dipertahankan;
konfigurasi model privat tidak diubah. Keterangan Metodologi/unduhan diselaraskan
dengan status ini, tanpa mengubah metrik atau model.

Referensi desain UI lama tetap menjadi dasar tabel/dialog, dengan shell putih–teal
existing. Tidak ada grafik operasional baru atau animasi per baris. Rincian
verifikasi tahap ini: [MONITORING_STAGE2.md](MONITORING_STAGE2.md).

---

Bagian berikut merupakan riwayat implementasi sebelum tahap kedua; keputusan
terbaru di atas menggantikan uraian navigasi Simulasi dan panel model lama.

**Redesign 29 Oktober 2026:** gaya Beranda/Kualitas terbaru, toolbar ringkas,
ringkasan seluruh hasil filter dalam satu baris, tabel dominan dan dialog detail
native. Lihat [MONITORING_REDESIGN.md](MONITORING_REDESIGN.md) untuk implementasi,
verifikasi terbaru dan batas tampilan. Catatan 24 Oktober di bawah merupakan
rekam tahap sebelumnya, bukan status desain/fitur terbaru.

Detail kini menyediakan Simulasikan Pokok, membuka skenario baca-saja dengan
kode anonim dan publikasi yang sama. Lihat [SIMULATION.md](SIMULATION.md).

Implementasi pada `pages/executive/monitoring.py` menggunakan pasangan referensi
desain UI `references/pimpinan/pemantauan_prioritas_bi_bmt_lubuk_malako/`
(`screen.png` dan `code.html`). Detail memakai susunan dari pasangan
`references/pimpinan/detail_pembiayaan_bi_bmt_lubuk_malako/` dalam dialog
baca-saja sehingga filter, pencarian, dan pagination daftar tetap terjaga.
Inter lokal, header, sidebar 224 px, formatter, filter dimensi, dan warna
kategori memakai komponen bersama. HTML referensi memakai Plus Jakarta Sans
dan sidebar 240 px; keputusan Inter/sidebar bersama tetap dipertahankan.

## Cakupan dan pengurutan

**Penjelasan Dasar daftar (8 November 2026):** Perlu Ditinjau mencakup pembiayaan
dengan tunggakan pokok tercatat (> 0) atau kolektibilitas Kurang Lancar, Diragukan,
atau Macet. Pembiayaan Lancar tetap dapat muncul jika memiliki tunggakan pokok.
Daftar ini tidak ditentukan oleh skor model. Kolom Alasan Ditinjau tetap
menjelaskan kondisi setiap record; hitungan menunggak dan KL/D/M dapat beririsan
dan tidak dijumlahkan. Ini penjelasan atas aturan yang sudah ada, bukan perubahan
kriteria, filter, urutan atau rumus.

- Awal: **Perlu Ditinjau**, tunggakan pokok > 0 ATAU kolektibilitas KL/D/M.
  Setiap fakta muncul sekali. **Semua Pembiayaan** tidak menerapkan syarat ini.
- Marketing dan sektor menggunakan ID dari kamus terkait publikasi. Semua
  filter digabung AND: dimensi, kolektibilitas, kondisi tunggakan, dan pencarian.
- Kolektibilitas mendukung semua kategori, L/KL/D/M, kelompok KL/D/M, dan
  Tidak dikenali. Kondisi tunggakan mendukung Semua, positif, dan nol.
- Pencarian hanya pada kode anonim, tidak peka kapital, mendukung potongan kode.
  LOCATE memakai parameter; karakter wildcard/SQL diperlakukan sebagai teks.
- Urutan awal: tunggakan terbesar, outstanding terbesar, ID fakta menaik.
  Pilihan lain: outstanding terbesar; jatuh tempo paling awal/akhir (NULL/anomali
  terakhir). Setiap pilihan memiliki tie-breaker ID yang deterministik.
- Pagination server: 5/10/25/50 baris, awal 10. Halaman terlalu besar
  dikembalikan ke halaman terakhir. Perubahan filter/sort/ukuran mereset halaman.
- Ringkasan kontrak, outstanding, tunggakan, kontrak menunggak dan KL/D/M
  dihitung untuk **seluruh hasil filter**, sebelum LIMIT/OFFSET. Menunggak dan
  KL/D/M dapat tumpang tindih; keduanya tidak dijumlahkan sebagai kontrak unik.

Alasan per kontrak berasal dari tunggakan positif dan kolektibilitas sumber.
Pada Semua, kontrak yang tidak memenuhi aturan diberi penjelasan cakupan.
Prioritas hanya urutan pemeriksaan kondisi tercatat, bukan skor/prediksi risiko.

## Penyimpanan dan keamanan

`src/database/monitoring.py:get_monitoring` membuka transaksi READ ONLY /
REPEATABLE READ, membaca current_publications sekali, lalu memakai versi itu
untuk pilihan dimensi, ringkasan, halaman tabel, dan detail. Tidak ada cache
global hasil/identitas. Query berparameter, pilihan ORDER BY dari allowlist,
nominal Decimal. Tidak ada skema, indeks, migrasi, ETL, atau publikasi baru.
MySQL lokal yang diperiksa: 8.4.3.

Kode `PB-{dataset minimal 6 digit}-{fact minimal 6 digit}` memakai formatter
yang sama dengan Beranda. Kode detail divalidasi dan harus menunjuk dataset
publikasi yang sedang dibaca; versi lama ditolak dengan pesan pilih ulang.
Query tidak membaca/join rekening atau identitas anggota. Nilai sumber yang
ditampilkan di HTML di-escape. Informasi kontrak mencakup nominal awal,
realisasi, tenor/kode satuan, kode jenis/akad bila ada, serta dimensi terkait.
Kode sumber tidak diterjemahkan menjadi deskripsi berdasarkan dugaan.

Guard executive diterapkan pada halaman, tindakan baca sebelum/sesudah akses
data, dan dialog detail. Admin saja tidak mendapat halaman ini. Tombol detail
mengirim kode melalui komponen resmi Streamlit v2; payload selalu divalidasi
ulang di layanan. Tidak ada bypass autentikasi atau kredensial di komponen.
Dialog tidak mengubah kontrak atau cakupan data. Galat driver tidak ditampilkan.

Tanggal posisi unknown tetap dinyatakan di header. Jatuh tempo valid boleh
ditampilkan dan diurutkan, tanpa hari terlambat/sisa hari terhadap komputer.
Anomali jatuh tempo sebelum realisasi ditampilkan —, durasi analitik NULL, dan
tidak dipakai sebagai tanggal valid saat pengurutan. Kontrak tetap masuk nominal.

## Batas fungsi

Skor model, riwayat tindak lanjut dan penugasan belum terintegrasi.
Simulasi pokok dan halaman metodologi telah tersedia; checkbox skor yang
tidak memiliki fungsi tidak ditampilkan pada redesign.
Tidak ada skor risiko, label tinggi/sedang/rendah, atau data tindak lanjut contoh.
Detail adalah dialog nyata dengan data kontrak terpublikasi, bukan placeholder.
Beranda dan Kualitas memiliki tautan native ke halaman Pemantauan yang tersedia.

## Menjalankan

```powershell
.venv/Scripts/python.exe -m streamlit run app.py
```

Masuk memakai akun executive yang sudah disiapkan. Tidak ada akun otomatis.

```powershell
$env:BI_BMT_MYSQL_TESTS='1'
$env:BI_BMT_TEST_DB='bi_bmt_test_monitoring_20261024'
.venv/Scripts/python.exe -m unittest tests.test_monitoring.MonitoringTests tests.test_executive_home.ExecutiveHomeTests tests.test_portfolio_quality.PortfolioQualityTests tests.test_portfolio_quality.QualitySummaryTests tests.test_active_kpis.ActiveKPIMySQLTests tests.test_auth_ui tests.test_auth_actions tests.test_login_presentation -q
```

Helper membuat database baru bi_bmt_test_* dan menolak bi_bmt sebagai target
penulisan. Tidak membersihkan database lama, kandidat atau riwayat. Browser
memakai `tests/prepare_monitoring_browser.py`, app.py langsung dengan DB_NAME
tervalidasi dari konfigurasi tes, serta login Argon2id akun sintetis. Berkas
kredensial sementara diabaikan Git dan dihapus setelah pemeriksaan.

## Verifikasi 24 Oktober 2026

- 44 tes regresi lulus. Sembilan tes Pemantauan/tindakan terlindungi diulang
  setelah perubahan akhir dan lulus. Tes tambahan menemukan urutan tanggal
  anomali sempat memakai nilai mentah; ORDER BY kini memakai tanggal valid/NULL
  dan tesnya lulus. Kompilasi Python lulus.
- Filter gabungan/reset, pencarian literal, dua cakupan daftar, kolektibilitas
  unknown, nominal nol, tanpa publikasi, data kosong, pagination dengan total
  penuh, detail/versi lama/tanggal anomali, guard, dan gangguan DB diperiksa.
  Tes pergantian pointer membuktikan hanya satu publikasi dibaca dalam request.
- Chrome melalui app.py asli memeriksa pencarian, filter KL/D/M dan tunggakan,
  sort, halaman berikut/sebelumnya dengan ringkasan tetap, dialog detail dan
  kembali dengan pencarian terjaga, tautan Beranda/Kualitas, serta logout/login.
  Tidak memakai wrapper UI atau bypass autentikasi.
- Desktop 1366×768, 1440×900, 982×776 CSS px DPR 1,25: sidebar terbuka/tertutup,
  logo/menu terlihat, offset konten hilang saat tertutup, tabel scroll internal
  dan tidak melebarkan halaman. Ponsel tidak diuji sesuai lingkup tugas.
- HTML target dan aplikasi dibandingkan pada 1440×1200 DPR 1, scale 1.
  Judul 26 px, padding panel 24 px, radius 12 px; font nyata Inter lokal.
  Screenshot seluruh halaman mempertahankan lebar/DPR sambil menyesuaikan
  tinggi viewport. Jumlah/panjang baris mengikuti data dan ukuran halaman,
  sehingga tinggi tabel berbeda dari contoh empat baris pada referensi.

Artefak: `docs/screenshots/monitoring/`, termasuk `measurements.json`, screenshot
seluruh halaman sidebar terbuka, dialog detail, dan regresi Beranda/Kualitas.
Screenshot browser berisi data sintetis. Pengujian ini bukan UAT sesi pengguna.

Rekonsiliasi baca-saja bi_bmt (publikasi 1, dataset 34; ID bukan konstanta kode):

| Cakupan | Kontrak | Outstanding | Tunggakan pokok |
|---|---:|---:|---:|
| Semua | 427 | 6.497.629.974,00 | 213.735.116,00 |
| Perlu Ditinjau | 62 | 567.602.376,00 | 213.735.116,00 |
| Tunggakan positif | 62 | 567.602.376,00 | 213.735.116,00 |
| KL/D/M | 27 | 260.089.849,00 | 172.881.879,00 |

Pada publikasi ini seluruh 27 KL/D/M termasuk 62 kontrak menunggak. Ini hasil
aktual, bukan asumsi untuk publikasi berikutnya. Tanggal posisi tetap unknown.
Fingerprint seluruh isi bi_bmt identik dengan baseline sebelum pekerjaan;
tidak ada perubahan Excel, akun nyata, fakta, kamus, atau publikasi.

## Verifikasi lanjutan setelah pekerjaan dilanjutkan

Hasil 44 tes regresi, sembilan tes terarah, dan browser sebelumnya diperiksa
dari artefak yang tersimpan, bukan dijalankan ulang tanpa perubahan terkait.
Label kolektibilitas Indonesia, kontrol ringkas, dan NULL/anomali terakhir pada
urutan naik sudah terverifikasi pada pekerjaan sebelumnya.

Permintaan lanjutan juga memerlukan urutan tanggal turun. Pilihan
`maturity_desc` / Tanggal jatuh tempo paling akhir ditambahkan tanpa mengubah
susunan halaman. Kedua arah memakai tanggal valid yang sama, NULL/anomali
tetap terakhir, lalu tunggakan terbesar dan ID fakta sebagai tie-breaker.

Enam tes terdampak lulus (tests/monitoring-resume-tests.log): urutan dua arah
dengan tanggal valid/kosong/anomali, tiga halaman tanpa duplikasi/lompatan,
ringkasan penuh yang tetap, detail valid/NULL/versi lama, pointer snapshot
tunggal, kontrol UI/reset, guard dan gangguan koneksi. Paket 44 tes tidak diulang.
Kompilasi modul yang berubah lulus.

Pemeriksaan browser lanjutan menggunakan `scripts/check_monitoring_sort_visual.py`
dan app.py asli dengan akun sintetis/DB pengujian baru. Fixture browser kini
memuat tanggal valid, kosong, dan anomali untuk menguji urutan yang sebenarnya;
bukan hanya memilih opsi ketika seluruh tanggal kosong. Perbandingan HTML dan
pengukuran visual lama digunakan kembali karena desain/spacing tidak berubah.
Artefak terakhir berada di `docs/screenshots/monitoring-final/`; screenshot
seluruh halaman pada 1366/1440/982 mempertahankan lebar/DPR dan menyesuaikan
tinggi agar isi lengkap. Tidak ada pemeriksaan ponsel pada tahap ini.

Browser terarah terakhir lulus pada 1366×768, 1440×900, dan 982×776 DPR 1,25.
Urutan naik/turun diuji pada data bertanggal, termasuk halaman kedua/ketiga,
NULL/anomali terakhir, total ringkasan tetap, dan dialog detail valid/NULL yang
tidak mengubah halaman daftar. Font Inter lokal dan label Semua Kolektibilitas
terkonfirmasi; tidak ada overflow horizontal halaman. Peninjauan screenshot
menemukan label tombol pagination terpotong pada 982 px. Font/padding tombol
dirapikan secara scoped dan pemeriksaan browser diulang dengan assertion bahwa
teks tombol tidak terpotong; hasilnya lulus. Screenshot detail memakai tinggi
viewport yang cukup agar seluruh dialog terlihat. Kredensial sintetis sementara
dibersihkan setelah pengujian. Tidak ada pemeriksaan terkait yang tertunda;
UAT sesi pengguna dan fitur belum terintegrasi tetap menjadi batas yang dicatat.

Inspeksi akhir juga memperbaiki selector font dialog agar tidak menimpa font
Material Symbols pada ikon expander. Lebar kolom pagination ditambah agar
Sebelumnya/Berikutnya terbaca pada 982 px. Pemeriksaan visual terakhir memakai
mode visual_only, tidak mengulang tes fungsi tanggal yang sudah lulus; hasil
dan font aktual tersimpan dalam `final-visual-measurements.json`. Pengukuran
lebar teks terhadap ruang tombol serta font ikon detail lulus, disertai
peninjauan screenshot akhir.
