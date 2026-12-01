# Enam halaman keputusan pimpinan

| Halaman | Pertanyaan pimpinan | Bukti dan tindakan |
|---|---|---|
| Ringkasan Portofolio | Bagian mana perlu perhatian dan apa yang berubah sejak laporan sebelumnya? | Donat sisa pokok dengan NPF di tengah dan rincian kolektibilitas. Fokus pemeriksaan membuka daftar sesuai kelompok. Riwayat & Tren memisahkan riwayat versi dari perbandingan dua posisi resmi dengan cakupan dan definisi terverifikasi. |
| Pemantauan Pembiayaan | Kontrak mana perlu dikonfirmasi, mengapa, dan siapa marketingnya? | Tunggakan positif atau kolektibilitas KL/D/M. Detail memuat kondisi pokok, marketing, setoran terakhir jika tersedia dan simulasi pokok. |
| Jatuh Tempo Pembiayaan | Kontrak mana perlu diingatkan atau sudah melewati jatuh tempo dengan sisa pokok? | Posisi terkonfirmasi dan sisa pokok positif. Kelompok membuka Semua Pembiayaan, termasuk Lancar tanpa tunggakan. |
| Konsentrasi Portofolio | Di mana sisa pokok dan tunggakan terkonsentrasi? | Ringkasan temuan dan tabel peringkat Sektor, Tenor tercatat, serta Nominal awal. Pilih kelompok untuk melihat kontraknya. |
| Portofolio Marketing | Siapa perlu dukungan setelah memperhitungkan ukuran portofolio? | Kartu menampilkan cincin NPF berbasis sisa pokok dan porsi kontrak KL/D/M. Kuadran membandingkan kasus perlu ditinjau, tunggakan, dan sisa pokok. |
| Evaluasi Pembiayaan Selesai | Kelompok mana lebih sering terlambat dan mana lebih lama? | Proporsi terlambat dan median hari pada record terlambat per kelompok durasi. Kurva simulasi menunjukkan porsi kasus historis yang tercakup pada setiap porsi pemeriksaan. |

## Progres 25 November 2026

1. Sidebar dan bookmark dipetakan. Panduan Membaca Dashboard berada di Bantuan. Bookmark riwayat membuka tab kedua, evaluasi tetap pada URL historis.
2. Judul, tanggal posisi, KPI dan catatan pengecualian Jatuh Tempo sudah tersedia pada implementasi awal. Istilah sisa pokok diselaraskan di tampilan operasional.
3. Median dihitung pada agregasi historis setelah filter. Riwayat setoran dan verifikasi dijelaskan di bawah setelah diuji.

## Checkpoint 26 November 2026

- **Detail setoran.** Pembaca memakai ID rekening dari fakta pada publikasi yang sedang dibuka. Pembacaan event hanya aktif pada database sintetis yang namanya cocok dengan konfigurasi dan koneksi aktual. Cakupan rekening yang belum diverifikasi menampilkan “Riwayat belum tersedia”. Cakupan yang sudah diperiksa dan kosong menampilkan “Tidak ada setoran pokok tercatat dalam periode ini”.
- **Bukti historis.** Pembacaan lokal SQLRESULT lengkap pada tahap sebelumnya menghasilkan 3.709 record layak. Pada durasi ≤90 hari, 1.190 dari 2.600 record terlambat (45,77%), median 6 hari. Pada durasi >365 hari, 123 dari 771 terlambat (15,95%), median 18 hari. Median hanya menggunakan selisih tanggal selesai dan jatuh tempo tercatat yang positif, setelah filter.
- **Sumber transaksi.** Pemeriksaan lokal sebelumnya menemukan 420 dari 427 rekening aktif di empat berkas transaksi dengan pencocokan pengenal teks. Ada 45 kombinasi rekening/tanggal dengan beberapa baris berkode 300 dan pokok positif, serta 29 baris tambahan identik di dalam berkas. Nilai sama tidak membuktikan transaksi ganda. Pada fixture, event berbeda pada hari yang sama dipertahankan, ID event yang sama tidak dapat diimpor dua kali, dan pembalikan berlaku sejak tanggal efektifnya. ID event memecah seri tanggal secara deterministik tanpa mengklaim waktu transaksi intrahari.
- **Konfirmasi BMT.** Arti operasional kode 300, koreksi/pembalikan, identitas event antar-ekspor dan kelengkapan periode masih memerlukan konfirmasi. Pada 1.XLS ada 97 baris dengan tgl_trans tanggal 25–31 Juli 2026 sesudah posisi 24 Juli yang dicatat. Perlu klarifikasi BMT tentang saldo yang dicerminkan. Tanggal dan baris sumber dipertahankan.

### Hasil verifikasi per bagian

| Bagian | Pemeriksaan dan hasil | Batas penerapan |
|---|---|---|
| 1. Setoran | Lulus pada database sintetis. Dua rekening dengan digit sama dan panjang berbeda menghasilkan riwayat sendiri. Batas realisasi dan posisi inklusif. Impor ulang satu ID ditolak. Dua event sah bernilai sama ditampilkan terpisah. Pembalikan efektif pada posisi dikeluarkan, sedangkan pembalikan setelah posisi tidak mengubah tampilan posisi sebelumnya. Cakupan terverifikasi tanpa setoran dan cakupan tanpa bukti memberi dua status berbeda. | Produksi tetap menampilkan “Riwayat belum tersedia”. Tabel event dan cakupan hanya dibuat oleh fixture sintetis. |
| 2. Navigasi | Enam tautan utama dan satu tautan Bantuan. Browser berhasil membuka bookmark riwayat langsung ke tab kedua, kembali ke Kondisi Portofolio, serta mengakses evaluasi di URL historis. Admin dapat membuka Riwayat Unggahan dan ditolak pada kedua bookmark pimpinan. | Riwayat versi tetap terlihat dengan satu laporan. |
| 3. Evaluasi | Tes agregasi lulus untuk filter tahun, kelompok tanpa kasus terlambat, dan median pecahan. Pemeriksaan regresi juga mencakup simulasi cakupan historis. | Unit hitung adalah record selesai. Median dan proporsi menggunakan penyebut berbeda. |
| 4. Jatuh tempo | Browser membuka dua kontrak dalam kelompok 1–30 hari melalui Semua Pembiayaan, termasuk kontrak Lancar tanpa tunggakan. Reset cakupan dan halaman kedua daftar berfungsi. Tautan Ringkasan, Konsentrasi dan Marketing juga diuji. | Kelayakan bergantung pada tanggal posisi terkonfirmasi. |

Launcher resmi diuji pada 1440×900 dan 982×776 (DPR 1,25 pada 982). Pemeriksa awal membaca sidebar sebelum tautan selesai dirender pada viewport sempit. Setelah menunggu elemen tujuan, kedua ukuran lulus dengan pemeriksaan rute yang sama. Satu tes struktur awal gagal karena penanda BOM pada sumber Ringkasan. Setelah penanda dihapus, rangkaian 35 tes terarah lulus. Python dalam sandbox memberi peringatan pembersihan folder temporer saat keluar. Proses Chrome/server milik tes dihentikan dan akun fixture dinonaktifkan oleh pemeriksa browser.

[Bukti browser](screenshots/executive-decisions/browser.json) · [Detail setoran](screenshots/executive-decisions/setoran-982.png) · [Evaluasi](screenshots/executive-decisions/historis-ke-simulasi-1440.png)

**Checkpoint akhir, tab Riwayat & Tren.** Pemeriksaan kedua melalui launcher resmi lulus. Satu laporan tanpa posisi tetap tampil. Koreksi pada tanggal sama mempertahankan satu posisi. Pasangan tanpa bukti kesetaraan diblokir. Untuk Januari dan Februari sintetis yang disahkan, sisa pokok masing-masing Rp1.000 dan Rp2.000, tunggakan Rp60 dan Rp100, serta NPF 20% dan 25%. Hasil tetap merujuk pasangan tersebut saat Maret menjadi publikasi aktif. Akun admin ditolak. Manifest sementara dibersihkan. [Hasil pemeriksaan](screenshots/executive-decisions/trends/browser.json)

## Revisi indikator 27 November 2026

| Halaman | Penyajian dan cakupan |
|---|---|
| Ringkasan Portofolio | Kartu menampilkan rasio tunggakan terhadap sisa pokok dan posisi NPF terhadap acuan umum ≤ 5,00%. Fokus pemeriksaan menghitung Lancar dengan tunggakan positif dan KL/D/M sebagai kelompok terpisah. Kolektibilitas tidak dikenali dengan tunggakan muncul sebagai kelompok tambahan bila ada. Ketiganya mencakup seluruh kontrak unik Perlu Ditinjau. |
| Pemantauan Pembiayaan | Badge dan usia Lewat jatuh tempo mengikuti tanggal kontrak valid dan posisi terkonfirmasi pada publikasi yang sama. Filter Status Jatuh Tempo memeriksa seluruh cakupan sebelum pagination. Belum jatuh tempo mencakup tanggal setelah posisi. Drill-down Jatuh Tempo memilih kelompok persis dari halaman asal, termasuk syarat sisa pokok positif. Memilih status secara manual mengganti kelompok dan tetap memeriksa versi publikasi sampai reset. Pilihan kolektibilitas, marketing, dan sektor memakai dimensi database. Detail menampilkan angsuran nol yang tercatat. Bagian setoran hanya tampil ketika pembaca memberi cakupan riwayat yang tersedia. |
| Konsentrasi Portofolio | Semua dimensi menunjukkan porsi tunggakan kelompok dari total tunggakan cakupan dan rasio tunggakan terhadap sisa pokok kelompok. Rasio tidak tersedia bila penyebut nol. |
| Portofolio Marketing | Batang kualitas diurutkan menurut ukuran portofolio pada mode aktif. Tooltip memuat nominal tunggakan pokok dan komposisi per kategori. Kontrol di bawah grafik membuka Semua Pembiayaan dengan marketing terpilih, sektor, dan versi yang sama. Tab Beban Pemantauan membuka Perlu Ditinjau. |
| Evaluasi Pembiayaan Selesai | Grafik durasi memuat jumlah, proporsi, penyebut, dan median hari dari record terlambat per kelompok. Skala grafik simulasi cakupan memakai 0 hingga K untuk setiap skenario. |
| Header | Halaman pimpinan dan admin memakai komponen yang sama. Halaman berbasis posisi memakai format panjang Bahasa Indonesia dan menampilkan status jika tanggal belum dikonfirmasi. Profil tetap berada di sidebar. |

Filter disimpan per halaman selama sesi. Saat membuka halaman untuk pertama
kali lewat sidebar atau pencarian menu, halaman memakai nilai bawaannya
sendiri. Kunjungan ulang memakai pilihan halaman itu. Reset hanya berlaku
untuk halaman aktif.

Aksi eksplisit dari Ringkasan, Jatuh Tempo, tiga dimensi Konsentrasi, dan
kedua tab Marketing mengganti cakupan Pemantauan dengan filter sumber dan
versi publikasi terkait. Pemantauan memeriksa cakupan sebelum pagination dan
menolak konteks jika publikasi berubah. Reset Pemantauan menghapus filter
kiriman dan mengembalikan tab Perlu Ditinjau.

Panduan Membaca Dashboard memiliki tab Penggunaan Skor dan Data & Definisi.
Arti Indikator Dashboard dapat dicari di tab Data & Definisi. Unduhan
Dokumentasi Model tetap tersedia. Evaluasi Pembiayaan Selesai tetap
merupakan halaman utama tersendiri dengan simulasi cakupan historisnya.

### Berkas revisi

| Lokasi | Berkas |
|---|---|
| `pages/executive/` | `home.py`, `monitoring.py`, `maturity.py`, `concentration.py`, `marketing.py`, `historical.py` |
| `src/ui/executive/` | `layout.py`, `portfolio_summary.py`, `monitoring.py`, `maturity.py`, `concentration_analysis.py`, `marketing.py`, `historical.py`, `historical_coverage.py`, `history_trends.py`, `methodology.py` |
| `src/ui/admin/` dan `src/ui/shared/` | `admin/layout.py`, `admin/upload.py`, `admin/history.py`, `shared/header.py` |
| `src/database/` dan `src/services/` | `database/active_kpis.py`, `database/monitoring.py`, `services/maturity.py` |
| `assets/css/` | `workspace.css`, `executive.css`, `executive_modern_shell.css`, `portfolio_summary.css`, `monitoring.css`, `maturity.css`, `concentration_analysis.css`, `marketing.css`, `historical.css`, `admin.css`, `admin_history.css`, `admin_upload_redesign.css` |
| `scripts/` | `check_dashboard_copy_browser.py`, `check_maturity.py`, `check_marketing_stage6_browser.py`, `check_portfolio_summary.py`, `check_historical_redesign.py`, `check_admin_demo.py`, `check_admin_history_browser.py`, `check_admin_history_redesign.py`, `check_admin_upload_browser.py`, `check_admin_upload_redesign.py` |
| `tests/` | `test_portfolio_summary.py`, `test_executive_home.py`, `test_monitoring.py`, `test_monitoring_redesign.py`, `test_maturity.py`, `test_concentration.py`, `test_concentration_stage4.py`, `test_marketing_portfolio.py`, `test_marketing_redesign.py`, `test_marketing_stage5.py`, `test_marketing_stage6.py`, `test_historical_coverage.py`, `test_historical_readiness.py`, `test_historical_redesign.py`, `test_history_redesign.py`, `test_history_trends.py`, `test_methodology_redesign.py`, `test_model_wording.py` |
| `docs/` | `EXECUTIVE_DECISIONS.md`, `kpi_definitions.md` |

### Verifikasi

- Suite Python lengkap mencatat 466 lulus dan 3 tes integrasi model yang
  dilewati karena fixture khususnya tidak diaktifkan. Setelah perubahan
  terakhir, 89 tes terkait filter dan akses serta 10 tes Panduan lulus.
  Jumlah regresi tersebut tidak ditambahkan ke jumlah suite. Tes Node
  untuk sinyal animasi dialog juga lulus.
- Chromium headless melalui launcher resmi dengan akun dan skema sintetis
  lulus pada 1366×768, 1440×900, dan 982×776 dengan DPR 1,25. Pemeriksaan
  mencakup kedua peran, header, empat jalur ke Pemantauan, badge dan usia
  lewat jatuh tempo, pagination, reset lintas halaman, urutan Marketing per
  mode, sumbu 38/75/149, fokus tab Konsentrasi, serta penolakan aksi dari
  publikasi lama. Akun dan proses pengujian ditutup.
  [Bukti browser](screenshots/ui-indicators-2026-11-27/browser.json)
- Rekonsiliasi baca-saja publikasi 3, dataset 54 pada 24 Juli 2026 menghasilkan
  427 kontrak, sisa pokok Rp6.497.629.974,00, tunggakan pokok Rp213.735.116,00
  (3,29%), NPF 4,00%, 62 Perlu Ditinjau (35 Lancar menunggak dan 27 KL/D/M),
  serta 17 lewat jatuh tempo. Fingerprint isi fakta, dimensi, metadata
  publikasi, 16 berkas terlindungi, dan staging Git cocok dengan baseline awal.
  [Rekonsiliasi](screenshots/ui-indicators-2026-11-27/read-only-reconciliation.json)

### Verifikasi filter lokal dan Panduan, 28 November 2026

- Suite Python lengkap lulus 482 tes tanpa skip. Tes JavaScript untuk
  controller animasi juga lulus. [Hasil Python](screenshots/final-polish-filter-panduan/python-suite.json)
- Chromium melalui launcher resmi memeriksa sembilan aksi drill-down pada
  1440×900. Cakupan dan urutan baris Pemantauan cocok dengan publikasi, filter,
  dan kelompok sumber. Saat filter Jatuh Tempo berubah, pemilih kelompok
  menyegarkan angka pada label sambil mempertahankan pilihan yang masih sah.
  [Bukti drill-down](screenshots/final-polish-filter-panduan/browser.json)
- Navigasi dan drill-down Marketing diperiksa juga pada 1366×768 dan
  390×844. Konteks lama ditolak setelah publikasi sintetis berganti.
  [Bukti layar desktop dan sempit](screenshots/final-polish-filter-panduan/filters-narrow-browser.json)
- Dua tab Panduan dan reflow diperiksa pada ketiga viewport. Pemeriksaan
  mencakup fokus keyboard, pencarian indikator, tautan dari pencarian menu,
  unduhan Markdown, dan fallback URL lama. Grafik durasi dan tiga kapasitas
  simulasi di Evaluasi Pembiayaan Selesai juga diuji di browser.
  [Bukti Panduan](screenshots/final-polish-filter-panduan/guide-browser.json)
- Rekonsiliasi baca-saja kembali cocok dengan publikasi 3 pada 24 Juli 2026.
  Proses pengujian ditutup dan akun sintetis dinonaktifkan.
  [Hasil rekonsiliasi](screenshots/final-polish-filter-panduan/read-only-reconciliation.json)

### Keputusan visualisasi Konsentrasi Portofolio

Ketiga tab memakai strip temuan yang mengikuti filter aktif dan tabel tiga
kolom. Tabel memuat kelompok dan jumlah kontrak, sisa pokok, serta tunggakan
pokok. Baris diurutkan dari tunggakan terbesar, lalu sisa pokok terbesar
jika tunggakan sama. Nominal penuh tersedia pada tooltip, sedangkan
persentase menunjukkan porsi terhadap total indikator sejenis dalam cakupan.

Batang mini memakai skala maksimum masing-masing kolom. Nilai terbesar
mengisi lintasan dan Rp0 memiliki batang kosong. Penanda tipis membantu
menunjukkan nilai positif yang sangat kecil. Tampilan ini menggantikan
grafik dua titik serta kolom rasio tunggakan terhadap sisa pokok kelompok.
Filter lokal dan aksi Lihat pembiayaan mengikat kelompok yang dipilih ke
Semua Pembiayaan pada publikasi yang sama.

Browser melalui launcher resmi memeriksa ketiga tab pada 1440×900, 1366×768,
390×844, dan 320×844 CSS px. Urutan, nominal penuh dan geometri batang cocok
dengan data sintetis. Rasio kontras terendah pada teks tabel, strip temuan
dan tab yang diukur adalah 5,47:1. Fokus keyboard, reduced motion, ketiga
drill-down desktop dan drill-down sektor pada 390 px juga lulus.
[Bukti browser](screenshots/konsentrasi-ranking-table/browser.json)

Rekonsiliasi baca-saja posisi 24 Juli 2026 kembali cocok dengan publikasi 3.
[Hasil rekonsiliasi](screenshots/konsentrasi-ranking-table/read-only-reconciliation.json)

Suite lengkap lulus 483 tes Python tanpa skip dan 1 tes JavaScript. Proses
browser dan launcher tes ditutup serta akun sintetis dinonaktifkan.
[Hasil suite Python](screenshots/konsentrasi-ranking-table/python-suite.json)

### Diversifikasi visual pada tiga halaman

- **Ringkasan Portofolio.** Donat memakai porsi sisa pokok tiap kolektibilitas
  dari publikasi dan filter aktif. Angka tengah mengikuti NPF dari KPI,
  dengan T/A untuk data yang belum memenuhi syarat. Daftar sejajar memuat
  jumlah kontrak, nominal penuh melalui tooltip, dan porsi masing-masing.
- **Portofolio Marketing.** Kualitas Portofolio memakai satu tampilan
  kartu tanpa toggle. Setiap marketing, termasuk yang memiliki satu kontrak,
  mendapat cincin NPF berbasis sisa pokok dengan porsi Lancar, KL/D/M, dan
  kategori tidak dikenali bila ada. Pusat cincin menampilkan T/A jika sisa
  pokok nol, nominal tidak tersedia, atau terdapat kolektibilitas tidak
  dikenali. Setiap kartu juga menampilkan jumlah dan porsi kontrak KL/D/M
  terhadap kontrak aktif marketing tersebut. Kartu diurutkan dari sisa pokok
  terbesar, lalu jumlah kontrak aktif terbanyak jika sisa pokok sama.
  Rincian kolektibilitas memuat kedua ukuran. Tombol kartu membuka Semua
  Pembiayaan sesuai marketing, sektor, dan publikasi.
  Kuadran beban memakai jumlah kasus Perlu Ditinjau pada sumbu X dan tunggakan
  pada sumbu Y. Luas gelembung mengikuti sisa pokok dengan batas ukuran.
  Rata-rata dihitung berdasarkan marketing yang memiliki kedua nilai sumbu.
  Label individual dan garis penghubung tetap terlihat saat titik berdekatan.
- **Evaluasi Pembiayaan Selesai.** Kurva memakai 101 titik dari agregat
  LightGBM terverifikasi. Titik aktif memakai jumlah dipilih dibagi 742 pada
  sumbu X dan kasus terlambat tercakup dibagi 285 pada sumbu Y. Pilihan 5%,
  10%, dan 20% serta ekspektasi kasus acak tetap tersedia.
  [Agregat verifikasi](analysis/lightgbm-ranking-first/results.json)

SVG disematkan sebagai data URI pada gambar dalam `st.html()`, sesuai
sanitizer HTML Streamlit. Label tetap berupa HTML dan tombol drill-down
tetap memakai kontrol native Streamlit.

#### Verifikasi setelah penyatuan kartu Marketing, 28 November 2026

- Suite lengkap lulus **484 tes Python dan 1 tes JavaScript**, tanpa skip.
  Tes mencakup geometri SVG, dua penyebut, serta tampilan kosong, tunggal,
  dan nol. Kasus seri sisa pokok diuji ulang dengan urutan nama yang
  berlawanan untuk memastikan jumlah kontrak menjadi pemecah seri.
  [Hasil suite Python](screenshots/diversifikasi-visual-non-batang/python-suite.json)
- Chromium melalui launcher resmi dan akun sintetis memeriksa empat visual
  pada 1440×900, 1366×768, 390×844, dan 320×844 CSS px. Ketiga pilihan
  cakupan, fokus keyboard, reduced motion, dan reflow lulus. Kontras terendah
  pada sampel teks grafik yang diukur adalah 5,47:1. Kesembilan aksi
  drill-down cocok dengan kontrak dan cakupan sumber, filter tetap terisolasi,
  dan kedua tab Panduan dapat dibuka.
  Kartu Marketing diperiksa untuk urutan, NPF, porsi kontrak KL/D/M, dan
  jarak label 100% dari tepi dalam cincin. Rincian kartu dengan satu kontrak
  juga diperiksa pada 390 px.
  [Bukti browser](screenshots/diversifikasi-visual-non-batang/browser.json)
- Rekonsiliasi baca-saja publikasi 3, dataset 54, pada posisi 24 Juli 2026
  kembali menghasilkan 427 kontrak, sisa pokok Rp6.497.629.974, tunggakan
  Rp213.735.116 (3,29%), NPF 4,00%, 62 Perlu Ditinjau, dan 17 lewat jatuh
  tempo.
  [Hasil rekonsiliasi](screenshots/diversifikasi-visual-non-batang/read-only-reconciliation.json)
- Proses, profil browser, dan berkas sementara pengujian dibersihkan. Akun
  sintetis pengujian dinonaktifkan dan hash kata sandinya dibersihkan.
  [Bukti pembersihan](screenshots/diversifikasi-visual-non-batang/cleanup.json)

[Donat Ringkasan](screenshots/diversifikasi-visual-non-batang/ringkasan-1440.png) ·
[Kartu Marketing](screenshots/diversifikasi-visual-non-batang/marketing-kualitas-1366.png) ·
[Kartu satu kontrak](screenshots/diversifikasi-visual-non-batang/marketing-kualitas-satu-kontrak-390.png) ·
[Kuadran beban](screenshots/diversifikasi-visual-non-batang/marketing-beban-390.png) ·
[Kurva cakupan](screenshots/diversifikasi-visual-non-batang/kurva-cakupan-320.png)

## Konsolidasi NPF & 3 Kartu KPI — Ringkasan Portofolio, 28 November 2026

Memperbarui penempatan kartu pada revisi 27 November 2026 untuk menghilangkan pengulangan angka NPF di halaman `Ringkasan Portofolio`:

- **Baris KPI atas (3 kartu):** `Kontrak aktif`, `Sisa pokok pembiayaan`, dan `Tunggakan pokok` (beserta subteks rasio terhadap sisa pokok dan tooltip nominal penuh) disusun dalam grid tiga kolom pada desktop dan ditumpuk satu kolom pada layar sempit (`≤ 680 px`).
- **Panel `Komposisi kolektibilitas`:** angka NPF dipusatkan di tengah donat SVG (`NPF (KL/D/M)` atau `T/A`), indikator `Acuan umum NPF ≤ 5,00%` beserta lencana status (`Dalam acuan` / `Di atas acuan` hanya saat NPF tersedia) dipindahkan ke header kanan atas panel menggantikan ringkasan `Gabungan KL/D/M`, dan konteks pembilang ringkas (`KL/D/M: <n> kontrak (<porsi>%) · <nominal>`) ditampilkan di bawah donat dengan tooltip nominal penuh tanpa mengulang persentase NPF.
- **Komponen tetap:** tabel rincian kolektibilitas tiga kolom, panel `Fokus pemeriksaan` beserta tiga jalur drill-down ke `Pemantauan Pembiayaan`, filter lokal, tab `Riwayat & Tren`, dan seluruh rumus KPI/kolektibilitas tetap dipertahankan.

### Verifikasi konsolidasi NPF Ringkasan Portofolio

- **Suite tes:** `unittest discover -s tests` (`BI_BMT_MYSQL_TESTS=1`) menjalankan 590 item pengujian: **587 lulus, 0 gagal, 0 error**, dengan 3 tes `ModelUIDatabaseTests` dilewati karena fixture rahasia `BI_BMT_MODEL_UI_DB_TESTS` tidak diaktifkan; tes JavaScript `node tests/test_motion_presenter.mjs` lulus.
- **Rekonsiliasi baca-saja (24 Juli 2026):** publikasi 3, dataset 54 menghasilkan 427 kontrak, sisa pokok Rp6.497.629.974,00, tunggakan pokok Rp213.735.116,00 (3,29%), NPF 4,00%, 62 Perlu Ditinjau (35 Lancar menunggak dan 27 KL/D/M), serta 17 lewat jatuh tempo. [Hasil rekonsiliasi](screenshots/ringkasan-konsolidasi-npf/read-only-reconciliation.json)
- **Browser/CDP (`scripts.run_dashboard`, data & akun sintetis):** lulus pada viewport `1440×900`, `1366×768`, `390×844`, dan `320×844` dengan kontras minimum terukur `5,90:1`, fokus keyboard `#0f766e`, zero overflow/overlap/teks terpotong, filter Marketing/Sektor & Reset filter, tab `Riwayat & Tren`, tiga drill-down `Fokus pemeriksaan`, serta kondisi `Dalam acuan` (`4,00%`) dan `T/A`. Proses uji ditutup dan akun sintetis dinonaktifkan. [Bukti browser](screenshots/ringkasan-konsolidasi-npf/browser.json) · [Ringkasan 1440](screenshots/ringkasan-konsolidasi-npf/ringkasan-1440.png) · [Dalam acuan 1440](screenshots/ringkasan-konsolidasi-npf/dalam-acuan-1440.png) · [Komposisi 320](screenshots/ringkasan-konsolidasi-npf/komposisi-320.png)

## Polish ruang kerja pimpinan, 29 November 2026

Kanvas lembut membedakan panel putih, toolbar filter, serta wadah tindakan
Jatuh Tempo, Konsentrasi, dan Marketing. Sidebar putih mendapat aksen menu
aktif dan kartu profil. Tab dan segmen memakai tampilan pil dengan satu
garis fokus zamrud. Pada 320 px, margin samping 16 px memberi ruang bagi
label pilihan yang panjang.

Ringkasan tetap memakai tiga kartu KPI dan NPF di panel donat. Metrik
Konsentrasi, Marketing, Evaluasi, dan simulasi cakupan memakai kartu
ringkas dengan digit tabular. Kapsul tanggal mendapat titik hijau hanya
ketika posisi laporan terkonfirmasi. Tabel Pemantauan dan Konsentrasi
memakai sorotan baris saat ditunjuk. Reduced motion menonaktifkan transisi
sorotan.

- `unittest discover -s tests` dengan `BI_BMT_MYSQL_TESTS=1` lulus
  590 tes, tanpa gagal, error, atau skip. `node tests/test_motion_presenter.mjs`
  juga lulus. [Python](screenshots/polish-executive-ui/python-suite.json) ·
  [JavaScript](screenshots/polish-executive-ui/javascript-suite.txt)
- Chromium melalui `scripts.run_dashboard` memeriksa tujuh halaman pimpinan
  pada 1440×900, 1366×768, 390×844, dan 320×844 dengan data sintetis.
  Tidak ada overflow pada halaman atau label filter yang terpotong.
  Kontras terendah pada sampel teks adalah 5,56:1. Pemeriksaan mencakup
  fokus keyboard, reduced motion, hover tabel, dan lencana tanggal yang
  belum terkonfirmasi. Kesembilan drill-down diuji pada desktop dan cocok
  dengan filter serta publikasi sumber. Filter tetap terisolasi antarhalaman.
  [Bukti CDP](screenshots/polish-executive-ui/browser.json)
- Properti terukur Login dan properti gaya serta geometri header dan kanvas
  Admin cocok dengan acuan. Perbandingan Admin mengecualikan tinggi
  formulir dinamis dan lebar sidebar selama transisi pada layar sempit.
  Radius kiri atas Login tercatat 32 px di desktop dan 28 px di layar
  sempit pada kedua pengukuran.
  [Acuan isolasi](screenshots/polish-executive-ui/isolation-baseline.json)
- Rekonsiliasi baca-saja posisi 24 Juli 2026 cocok dengan publikasi 3,
  dataset 54. Ada 427 kontrak, sisa pokok Rp6.497.629.974,00, tunggakan
  Rp213.735.116,00 (3,29%), NPF 4,00%, 62 Perlu Ditinjau, dan 17 lewat
  jatuh tempo. [Bukti rekonsiliasi](screenshots/polish-executive-ui/read-only-reconciliation.json)
- Proses, profil browser, dan skrip sementara sudah dibersihkan. Akun
  sintetis dinonaktifkan dan hash sandinya dihapus.
  [Bukti pembersihan](screenshots/polish-executive-ui/cleanup.json) ·
  [Status dan statistik diff Git](screenshots/polish-executive-ui/git-final.txt)

[Ringkasan 1440](screenshots/polish-executive-ui/home-1440.png) ·
[Konsentrasi 1440](screenshots/polish-executive-ui/concentration-1440.png) ·
[Marketing 1440](screenshots/polish-executive-ui/marketing-1440.png) ·
[Pemantauan 320](screenshots/polish-executive-ui/monitoring-320.png) ·
[Panduan 320](screenshots/polish-executive-ui/methodology-320.png) ·
[Login 1440](screenshots/polish-executive-ui/login-1440.png)

## Konsolidasi acuan NPF ke donat — Ringkasan Portofolio, 29 November 2026

Menyatukan indikator acuan NPF ke area donat panel `Komposisi kolektibilitas` dan menghapus pengulangan jumlah kontrak KL/D/M di bawah donat:

- **Header panel bersih:** blok `Acuan umum NPF ≤ 5,00%` dan lencana status dilepas dari pojok kanan atas header panel.
- **Tengah donat SVG:** menampilkan angka NPF (`NPF (KL/D/M)` atau `T/A`), diikuti kapsul status acuan (`Dalam acuan` `#E8F5EE`/`#14532D` atau `Di atas acuan` `#FEF2F2`/`#991B1B`) hanya saat NPF tersedia (tidak tampil saat `T/A`).
- **Strip 2 baris di bawah donat (`#F8FAF9`, border `#E2E8E5`, radius `10px`):** menghitung `batas_acuan = 0,05 × total_sisa_pokok` dan `selisih_acuan = batas_acuan - sisa_pokok_KL/D/M`. Saat NPF tersedia menampilkan `Acuan umum ≤ 5,00%` dengan `Ruang ke acuan: <nominal>` (`Tepat di acuan 5,00%` bila nol) atau `Melewati acuan: <nominal>` dan `Total sisa pokok KL/D/M: <nominal>` beserta tooltip nominal penuh; saat `T/A` menampilkan `Acuan umum NPF ≤ 5,00%` dan `Status acuan belum tersedia untuk cakupan ini`.
- **Komponen tetap:** 3 kartu KPI atas, tabel 3 kolom, panel `Fokus pemeriksaan` beserta 3 drill-down, filter lokal, tab `Riwayat & Tren`, serta seluruh halaman lain, Login, dan Admin tetap tidak berubah.

### Verifikasi konsolidasi acuan NPF ke donat

- **Suite tes:** `unittest discover -s tests` (`BI_BMT_MYSQL_TESTS=1`) menjalankan 590 item pengujian: **587 lulus, 0 gagal, 0 error**, dengan 3 tes `ModelUIDatabaseTests` dilewati karena fixture rahasia `BI_BMT_MODEL_UI_DB_TESTS` tidak diaktifkan; tes JavaScript `node tests/test_motion_presenter.mjs` lulus. [Hasil suite Python](screenshots/ringkasan-donat-acuan/python-suite.json)
- **Rekonsiliasi baca-saja (24 Juli 2026):** publikasi 3, dataset 54 menghasilkan 427 kontrak, sisa pokok Rp6.497.629.974,00, tunggakan pokok Rp213.735.116,00 (3,29%), NPF 4,00%, sisa pokok KL/D/M Rp260.089.849,00, ruang ke acuan 5% Rp64.791.649,70 (`Rp64,79 juta`), 62 Perlu Ditinjau (35 Lancar menunggak, 27 KL/D/M), dan 17 lewat jatuh tempo. [Hasil rekonsiliasi](screenshots/ringkasan-donat-acuan/read-only-reconciliation.json)
- **Browser/CDP (`scripts.run_dashboard`, data & akun sintetis):** lulus pada `1440×900`, `1366×768`, `390×844`, dan `320×844` untuk kondisi `Di atas acuan`, `Dalam acuan`, `100,00%` (`320 px`), dan `T/A`. Jarak tepi dalam cincin donat minimum `17,57 px` (aman dari tabrakan), kontras minimum terukur `6,75:1`, fokus keyboard `#0f766e`, zero overflow/teks terpotong/overlap, dan tiga drill-down `Fokus pemeriksaan` tetap berjalan. Proses uji ditutup dan akun sintetis dinonaktifkan (`remaining_active_or_password_hash=0`). [Bukti browser](screenshots/ringkasan-donat-acuan/browser.json) · [Dalam acuan 1366](screenshots/ringkasan-donat-acuan/dalam-acuan-1366.png) · [Di atas acuan 320](screenshots/ringkasan-donat-acuan/di-atas-acuan-320.png) · [100% 320](screenshots/ringkasan-donat-acuan/seratus-persen-320.png) · [T/A 320](screenshots/ringkasan-donat-acuan/ta-unavailable-320.png)

## Status dan batas NPF di donat — Opsi 3, 29 November 2026

Kapsul memakai `Aman (≤ 5%)` atau `Waspada (> 5%)` menurut NPF sebelum
pembulatan. Label ini menjelaskan posisi NPF untuk cakupan terpilih terhadap
acuan umum. Strip memuat `Batas umum NPF 5,00%` dengan `Ruang aman`,
`Tepat di batas 5,00%` atau `Melewati batas`, diikuti `Total sisa pokok KL/D/M`.
Tooltip memuat batas nominal, selisih, dan nominal KL/D/M dalam rupiah penuh.
Saat `T/A`, kapsul tidak tampil dan strip memuat batas umum serta status yang
belum tersedia. Jumlah kontrak KL/D/M tetap dibaca di tabel dan Fokus pemeriksaan.

- Browser/CDP lewat launcher resmi memeriksa 17 kombinasi kondisi dan ukuran.
  Keterangan batas muat satu baris pada kedua ukuran desktop. Kontras minimum
  terukur 6,75:1. Jarak dalam minimum 13,54 px tercatat pada NPF 100,00% di
  320 px. Tata letak, fokus tooltip, dan tiga drill-down Fokus pemeriksaan
  lulus dengan data sintetis. [Bukti browser](screenshots/ringkasan-donat-acuan/opsi3-browser.json)
- Rekonsiliasi baca-saja publikasi 3/dataset 54 pada posisi 24 Juli 2026
  mengonfirmasi batas Rp324.881.498,70, sisa pokok KL/D/M Rp260.089.849,00,
  dan selisih Rp64.791.649,70. Tampilan baru memformatnya sebagai
  `Ruang aman: Rp64,79 juta`. [Bukti rekonsiliasi](screenshots/ringkasan-donat-acuan/opsi3-read-only-reconciliation.json)
- Suite Python dengan `BI_BMT_MYSQL_TESTS=1` menjalankan 590 tes dengan
  587 lulus, 0 gagal, 0 error, dan 3 tes integrasi UI model dilewati karena
  fixture privatnya tidak tersedia. `node tests/test_motion_presenter.mjs` lulus.
  [Bukti suite](screenshots/ringkasan-donat-acuan/opsi3-python-suite.json)
