# Enam halaman keputusan pimpinan

| Halaman | Pertanyaan pimpinan | Bukti dan tindakan |
|---|---|---|
| Ringkasan Portofolio | Bagian mana perlu perhatian dan apa yang berubah sejak laporan sebelumnya? | Kondisi Portofolio membuka daftar sesuai kelompok. Riwayat & Tren memisahkan riwayat versi dari perbandingan dua posisi resmi dengan cakupan dan definisi terverifikasi. |
| Pemantauan Pembiayaan | Kontrak mana perlu dikonfirmasi, mengapa, dan siapa marketingnya? | Tunggakan positif atau kolektibilitas KL/D/M. Detail memuat kondisi pokok, marketing, setoran terakhir jika tersedia dan simulasi pokok. |
| Jatuh Tempo Pembiayaan | Kontrak mana perlu diingatkan atau sudah melewati jatuh tempo dengan sisa pokok? | Posisi terkonfirmasi dan sisa pokok positif. Kelompok membuka Semua Pembiayaan, termasuk Lancar tanpa tunggakan. |
| Konsentrasi Portofolio | Di mana sisa pokok dan tunggakan terkonsentrasi? | Sektor, tenor per kode periode sumber, nominal awal. Pilih kelompok untuk melihat kontraknya. |
| Portofolio Marketing | Siapa perlu dukungan setelah memperhitungkan ukuran portofolio? | Kualitas Portofolio dan Beban Pemantauan memperlihatkan jumlah kontrak dan proporsinya. |
| Evaluasi Pembiayaan Selesai | Kelompok mana lebih sering terlambat dan mana lebih lama? | Proporsi terlambat dan median hari pada record terlambat per kelompok durasi. Simulasi cakupan memakai test historis tersendiri. |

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

Filter marketing dan sektor memakai persistensi sesi Streamlit yang sama
di halaman asal dan tujuan. Browser sempat menunjukkan pilihan marketing
lama muncul kembali ketika mode grafik diganti setelah reset di Pemantauan.
Persistensi yang seragam menjaga posisi reset pada pergantian halaman dan rerun.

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
