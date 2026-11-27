# Perbaikan frontend BI BMT Lubuk Malako — 27 November 2026

## Ringkasan

Sepuluh temuan diperbaiki dan diverifikasi di Chrome. Pergeseran awal Pemantauan berkurang, dengan sisa pergeseran saat shell Streamlit 1.66.1 dimuat. Tiga temuan terkait markup dan koneksi awal tetap dibatasi oleh API versi terpasang. Verifikasi memakai launcher resmi, database sintetis, serta kedua peran pada lima viewport. [Bukti browser/CDP](screenshots/frontend-fixes-2026-11-27/browser-verified.json) · [Re-audit](AUDIT_FRONTEND_2026-11-27.md)

## Status temuan

| ID | Status | Perubahan dan bukti |
|---|---|---|
| UI-01 | **FIXED & VERIFIED** | Halaman default Streamlit selalu memakai `/`. [Alias Admin terdaftar terpisah](../app.py#L30) memakai `st.Page` tersembunyi dan `st.switch_page` setelah guard. Tautan langsung `/admin-validasi`, login dari bookmark, refresh, `/`, serta tautan sidebar membuka formulir. Akses Pimpinan ditolak tanpa modal *Page not found*. [Admin 1440](screenshots/frontend-fixes-2026-11-27/final-bookmark-admin-1440.png) |
| UI-02 | **FIXED & VERIFIED** | Teks dan garis aktif kedua tab Ringkasan memakai teal `#16776b`. Kontras sampel naik dari **3,30:1 ke 5,41:1** pada latar putih. Fokus keyboard berupa garis teal 2 px. [Tab 1366](screenshots/frontend-fixes-2026-11-27/final-riwayat-tab-teal-1366.png) |
| UI-03 | **BLOCKED (LIMITASI STREAMLIT)** | Template Streamlit 1.66.1 menghasilkan `<html lang="en">` pada kedua peran. `st.set_page_config` tidak menyediakan bahasa dokumen. `st.context.locale` membaca preferensi browser. |
| UI-04 | **FIXED & VERIFIED** | Filter Ringkasan dan Konsentrasi serta pagination Pemantauan muat pada 390 dan 320 CSS px. Pada Pemantauan, lebar tampak/isi area utama sama-sama **380 px** dan **310 px**. Reset dan tombol Berikutnya menerima klik. [Ringkasan 390](screenshots/frontend-fixes-2026-11-27/final-summary-reflow-390.png) · [Pagination 320](screenshots/frontend-fixes-2026-11-27/final-pagination-320.png) |
| UI-05 | **BLOCKED (LIMITASI STREAMLIT)** | Sorotan aktif dan label menu utuh di kedua peran. Sidebar kustom menggunakan `st.page_link`, yang menandai halaman aktif lewat styling tanpa mengekspos `aria-current`. `st.navigation` bawaan memiliki semantik itu, tetapi tidak menawarkan pemasangan atribut pada tautan kustom yang dipakai workspace. [Sidebar Pimpinan](../src/ui/executive/layout.py#L27) |
| UI-06 | **FIXED & VERIFIED** | Jalur hitungan lama memakai formatter cadangan persen. Kartu kini merender bilangan bulat final sejak tampil. Animasi panel dan grafik tetap memakai controller yang sama. Observasi perubahan DOM saat memilih 5%, 10%, dan 20% di 1366 px (normal) dan 390 px (reduced motion) mencatat nol frame hitungan bersufiks `%`. Batas sumbu tetap **38, 75, 149 kasus**. [Simulasi 390](screenshots/frontend-fixes-2026-11-27/final-simulasi-20-390.png) |
| UI-07 | **PARTIALLY FIXED** | Pemantauan memakai slot header tetap dan `st.spinner` pada pembacaan daftar. CSS awal mencadangkan lebar sidebar 224 px sebelum konten muncul. Pergeseran tunggal terbesar turun dari **0,178 ke 0,156** pada sampel implementasi. Bootstrap dan pemunculan sidebar native masih menyumbang CLS. [Trace sebelum](screenshots/frontend-fixes-2026-11-27/perf-before-ui07.json) · [Trace implementasi](screenshots/frontend-fixes-2026-11-27/perf-final-width-ui07.json) |
| UI-08 | **FIXED & VERIFIED** | Riwayat & Tren, Panduan, dan Riwayat Unggahan menampilkan petunjuk geser saat wadah lebih kecil dari tabel. Ketiganya tetap dapat difokuskan dan digeser dengan tombol panah. Pada 390 px, lebar tampak/isi masing-masing **294/760**, **286/650**, dan **338/1.080 px**. [Riwayat](screenshots/frontend-fixes-2026-11-27/final-riwayat-petunjuk-390.png) · [Panduan](screenshots/frontend-fixes-2026-11-27/final-panduan-petunjuk-390.png) · [Unggahan](screenshots/frontend-fixes-2026-11-27/final-unggahan-petunjuk-390.png) |
| UI-09 | **FIXED & VERIFIED** | Label **Ilustrasi dashboard** terlihat di bawah pratinjau pada login desktop. [Login 1440](screenshots/frontend-fixes-2026-11-27/final-login-ilustrasi-1440.png) |
| UI-10 | **FIXED & VERIFIED** | Kode pembiayaan, badge jatuh tempo, dan aksi Detail menjadi **12 px**. Teks sekunder Riwayat Unggahan menjadi **12 px** dan tombolnya **13 px**. Ukuran dihitung dari computed style pada 1366 px. [Tabel Pemantauan](screenshots/frontend-fixes-2026-11-27/final-badge-jatuh-tempo-1366.png) |
| UI-11 | **BLOCKED (LIMITASI STREAMLIT)** | Frontend Streamlit 1.66.1 terlebih dahulu mencoba health dan host-config dengan prefiks rute pada deep link. CDP mencatat 404 prefiks, diikuti 200 pada endpoint root dan halaman berhasil tampil. `server.baseUrlPath` mengatur mount aplikasi, bukan daftar kandidat yang dicoba frontend. Launcher tetap memakai ASGI dan middleware resmi. [Launcher](../scripts/run_dashboard.py#L21) |
| UI-12 | **FIXED & VERIFIED** | Grid desktop berlaku di atas breakpoint 700 px. Aturan layar sempit menumpuk filter dan memecah pagination. Pada 390 px, toolbar 324 px memiliki isi 324 px, dibandingkan isi 608 px pada audit. [CSS bersama](../assets/css/executive.css#L137) · [CSS desktop](../assets/css/executive_modern_shell.css#L22) |
| UI-13 | **FIXED & VERIFIED** | `initial_sidebar_state="auto"` bekerja pada konteks Chrome baru. Sidebar mulai tertutup pada 390 px dan terbuka pada 982, 1366 serta 1440 px untuk kedua peran. Buka dan tutup manual juga diuji pada 390 px. |
| BI-01 | **FIXED & VERIFIED** | Badge berada di kolom **Jatuh Tempo** bersama tanggal. Dialog tetap menampilkan lama lewat berdasarkan tanggal posisi. Pada posisi belum dikonfirmasi, badge kosong dan filter status nonaktif. [Tabel](screenshots/frontend-fixes-2026-11-27/final-badge-jatuh-tempo-1366.png) · [Detail dan Escape](screenshots/frontend-fixes-2026-11-27/final-detail-1366.png) |

## Verifikasi

**Suite Python.** **475 lulus, 3 dilewati, 0 gagal** dalam 399,44 detik (exit 0). Semua 74 modul `tests/test_*.py` diperiksa dengan integrasi MySQL pada skema sintetis. Tiga tes integrasi Model UI memerlukan fixture privat lama dan merupakan opt-in terpisah. Run awal menemukan `unittest.FunctionTestCase` yang diimpor ikut dikoleksi sebagai tes mandiri. Opsi resmi pytest 8.4.2 `collect_imported_tests=false` memperbaiki koleksi tanpa mengubah assertion. Enam tes eksperimen bulanan tetap terkoleksi dan lulus. [JUnit akhir](screenshots/frontend-fixes-2026-11-27/pytest-verified-final.xml)

**Controller gerak.** Satu tes Node lulus melalui `node --test --test-isolation=none tests/test_motion_presenter.mjs`. Tes memastikan sinyal dialog memakai controller yang sudah terpasang.

**Rekonsiliasi BMT.** Pembaca KPI dan jatuh tempo pada transaksi baca-saja mengembalikan publikasi **3**, dataset **54**, posisi **24 Juli 2026** terkonfirmasi. Hasil cocok dengan baseline awal. [Rekonsiliasi aktual](screenshots/frontend-fixes-2026-11-27/read-only-reconciliation-final.json)

| Kontrak | Sisa pokok | Tunggakan pokok | NPF | Perlu Ditinjau | Lewat jatuh tempo |
|---:|---:|---:|---:|---:|---:|
| 427 | Rp6.497.629.974 | Rp213.735.116 (3,29%) | 4,00% | 62 (35 Lancar menunggak + 27 KL/D/M) | 17 |

**Browser.** Chrome/CDP memakai `scripts.run_dashboard` di loopback dengan akun sintetis, pada 1440×900, 1366×768, 982×776 (DPR 1,25), 390×844, dan reflow terarah 320 CSS px. Percobaan awal Admin tersela pergantian dokumen saat bookmark dan perpindahan tombol saat sidebar membuka. Pengulangan menunggu dokumen baru dan transisi selesai. Seluruh pemeriksaan Admin yang tersela kemudian lulus bersama pemeriksaan Pimpinan dan drill-down dari run utama. [Hasil gabungan](screenshots/frontend-fixes-2026-11-27/browser-verified.json)

**Pemuatan Pemantauan pada 1440×900.** CLS dihitung dari rentang pengamatan awal dengan `PerformanceObserver`, tanpa shift yang dipicu input. Cold load menonaktifkan cache browser. Waktu siap adalah saat tabel sudah dirender dan proses skrip mencapai keadaan siap. Hasil adalah sampel lokal sintetis.

| Sampel | CLS cold | Waktu siap cold | CLS warm | Waktu siap warm |
|---|---:|---:|---:|---:|
| Re-audit 27 November | 0,311–0,319 | 780–1.145 ms | — | sekitar 690 ms |
| Sebelum perbaikan layout | 0,325–0,376 | 919–983 ms | 0,367 | 774 ms |
| Implementasi, lebar sidebar dicadangkan | 0,308–0,309 | 894–975 ms | 0,308 | 734 ms |
| Pengulangan setelah suite selesai | 0,309–0,313 | 849–895 ms | 0,296 | 806 ms |

Sampel ulang mempertahankan pergeseran tunggal terbesar sebesar 0,156. CLS cold masih bertumpang tindih dengan baseline re-audit, sehingga perbaikan ditandai parsial. Waktu siap bervariasi antarsampel. [Trace pengulangan](screenshots/frontend-fixes-2026-11-27/perf-repeat-ui07.json) · [Pemantauan 1440](screenshots/frontend-fixes-2026-11-27/final-pemantauan-1440.png)

## Enam regresi yang diperiksa

1. Header bersama tetap menampilkan tanggal berformat Indonesia dan status tanggal belum dikonfirmasi. Nama peran tetap berada di sidebar.
2. Enam menu Pimpinan dan satu tautan Bantuan tetap utuh. Bookmark, guard, dan menu Admin bekerja sesuai peran.
3. Komposisi Perlu Ditinjau memakai kontrak unik. Acuan NPF dan rasio tunggakan tetap muncul, dengan hasil BMT cocok pada rekonsiliasi.
4. Empat jalur drill-down terverifikasi. Fixture membuka 14 kontrak dari Ringkasan, dua kontrak dari Jatuh Tempo termasuk Lancar tanpa tunggakan, 13 kontrak pada kelompok Konsentrasi, serta kelompok Marketing berisi 13 pada Kualitas dan enam pada Beban. Setelah publikasi sintetis berubah, filter yang terikat ke publikasi lama ditolak sebelum daftar tampil.
5. Kedua rasio Konsentrasi tampil di tiga tab. Mode jumlah menempatkan Marketing Z (13 kontrak) di atas A (9); mode rupiah menempatkan A (Rp1.700) di atas Z (Rp1.200). Median terlambat tetap inline dan sumbu simulasi mengikuti kapasitas. [Konsentrasi](screenshots/frontend-fixes-2026-11-27/final-konsentrasi-rasio-1366.png) · [Marketing](screenshots/frontend-fixes-2026-11-27/marketing-mode-rupiah-1366.png)
6. Tabel duplikatif tetap absen pada tampilan yang diperiksa. Detail menyembunyikan data opsional kosong. Escape menutup dialog, Simulasi Cakupan lulus dalam mode gerak normal dan dikurangi, serta dua tahap Admin setelah unggah tetap terkunci pada awal alur.

## Berkas dan pembersihan

Sebanyak 23 berkas implementasi dan tes tercakup dalam perbaikan ini. Daftar mencakup bagian yang dilanjutkan dari working tree.

| Bagian | Berkas |
|---|---|
| Rute dan layout pemuatan | `app.py`, `src/ui/shared/routes.py`, `pages/executive/monitoring.py`, `src/ui/executive/page_runtime.py` |
| Presentasi | `src/ui/executive/monitoring.py`, `src/ui/executive/historical_coverage.py`, `src/ui/shared/design.py`, `src/ui/executive/history_trends.py`, `src/ui/executive/methodology.py`, `src/ui/admin/history.py` |
| CSS | `assets/css/executive.css`, `assets/css/executive_modern_shell.css`, `assets/css/portfolio_summary.css`, `assets/css/monitoring.css`, `assets/css/history_trends.css`, `assets/css/admin_history.css`, `assets/css/methodology.css`, `assets/css/workspace.css`, `assets/css/login.css` |
| Ilustrasi | `assets/login/illustration.html` |
| Regresi Python | `tests/test_historical_coverage.py`, `tests/test_monitoring_redesign.py`, `tests/test_role_structure.py` |

Sebelum rerun, 51 skema milik sesi terputus diperiksa. Sebanyak 217 akun sintetis dinonaktifkan dan hash kata sandinya dikosongkan. Tiga direktori sementara milik sesi lama dibersihkan. Kedua run suite menonaktifkan akun yang dibuatnya dan memverifikasi nol akun aktif atau ber-hash. Run akhir memeriksa 39 skema dan menonaktifkan 188 akun. Ketiga run browser menutup launcher dan Chrome miliknya, menghapus profil sementara, dan memeriksa ulang akun. Pemeriksaan akhir menemukan nol profil, lease, dan port tes yang masih terbuka. Skema fixture tetap tersimpan. [Pembersihan sesi terputus](screenshots/frontend-fixes-2026-11-27/cleanup-interrupted.json) · [Pembersihan suite akhir](screenshots/frontend-fixes-2026-11-27/pytest-verified-cleanup.json) · [Pembersihan verifikasi tambahan](screenshots/frontend-fixes-2026-11-27/browser-final-supplement.json)

SHA-256 enam dokumen acuan dan baseline serta sidik staging Git cocok dengan catatan awal. Operasi pada `bi_bmt` terbatas pada rekonsiliasi baca-saja. Perubahan diterapkan pada routing dan presentasi. Penilaian browser terbatas pada Chrome lokal dan viewport emulasi yang tercantum. Pada 390 px, tangkapan layar Panduan masih memperlihatkan label yang terpotong di dalam area tab. [Pemeriksaan integritas](screenshots/frontend-fixes-2026-11-27/integrity-final.json)
