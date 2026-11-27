# Struktur halaman dan UI berdasarkan role

Catatan tahap lanjutan: polish visual setelah refactor dicatat di
[UI_POLISH.md](UI_POLISH.md). Bukti kesamaan AST di dokumen ini adalah hasil
tahap pemindahan struktur; fungsi presentasi kemudian disempurnakan secara
terpisah sesuai instruksi pengguna. Struktur, URL, key, dan aturan data tetap.

Refactor 28 Oktober 2026, tanpa perubahan desain, aturan bisnis, URL, role,
widget/session/component key, query, atau mekanisme cache/autentikasi. Referensi
desain UI tetap di `references/`; pembanding refactor adalah aplikasi sebelum
pemindahan. Berkas untracked pengguna dipertahankan. Tidak ada commit/push.

## Halaman dan URL

| Lama | Baru | url_path tetap |
|---|---|---|
| pages/admin_upload.py | pages/admin/upload.py | admin-validasi |
| pages/admin_history.py | pages/admin/history.py | admin-riwayat |
| pages/executive_home.py | pages/executive/home.py | pimpinan |
| pages/executive_quality.py | pages/executive/quality.py | kualitas-portofolio |
| pages/executive_monitoring.py | pages/executive/monitoring.py | pemantauan |
| pages/executive_concentration.py | pages/executive/concentration.py | konsentrasi |
| pages/executive_marketing.py | pages/executive/marketing.py | portofolio-marketing |
| pages/executive_historical.py | pages/executive/historical.py | analisis-historis |
| pages/executive_simulation.py | pages/executive/simulation.py | simulasi-jadwal |
| pages/executive_history_trends.py | pages/executive/history_trends.py | riwayat-tren |
| pages/executive_methodology.py | pages/executive/methodology.py | model-metodologi |

`app.py` tetap memakai `st.navigation` dengan `st.Page` dan `url_path` eksplisit,
bukan penemuan halaman otomatis. Halaman default tetap dapat berada di `/`,
sesuai perilaku sebelumnya dan role akun. Folder bertingkat terbukti berfungsi
melalui AppTest dan browser aplikasi asli. Guard tetap berada pada setiap
entrypoint; menyembunyikan navigasi bukan pengganti otorisasi tindakan.

## Modul UI

Semua path pada tabel berikut relatif terhadap `src/ui/`.

| Lama | Baru / tanggung jawab |
|---|---|
| assets.py | shared/assets.py — cache terbatas berkas aset publik |
| ROOT/ASSETS dalam modul UI | shared/paths.py — root tetap, tidak bergantung lokasi halaman |
| formatter dalam executive.py | shared/formatters.py — number, rupiah, compact_rupiah, percent |
| admin.py | admin/layout.py — sidebar, shell, dan komponen admin existing |
| upload_history.py | admin/history.py — tabel/filter/dialog riwayat |
| presentasi pages/admin_upload.py | admin/upload.py — render tiga tahap dan callback existing |
| executive.py: shell/filter/header | executive/layout.py |
| executive.py: kartu/komposisi/tabel Beranda | executive/home.py |
| concentration.py | executive/concentration.py |
| historical.py | executive/historical.py |
| history_trends.py | executive/history_trends.py |
| marketing.py | executive/marketing.py |
| methodology.py dan presentasi halamannya | executive/methodology.py |
| monitoring.py | executive/monitoring.py |
| portfolio_quality.py | executive/portfolio_quality.py |
| simulation.py | executive/simulation.py |
| treemap.py | executive/treemap.py |
| motion.py | executive/motion.py — khusus pimpinan |
| page_runtime.py | executive/page_runtime.py — loading frame khusus pimpinan |

Admin tidak mengimpor layout executive. `shared` tidak mengimpor komponen role.
Warna kolektibilitas/filter khusus pimpinan tetap di executive; tidak dipindahkan
ke shared. File lama dihapus lewat pemindahan; tidak ada wrapper kompatibilitas
atau implementasi ganda. Namespace package Python yang sudah digunakan proyek
dipertahankan, tanpa menambah `__init__.py` kosong.

Upload/metodologi menjadi entrypoint pendek yang memanggil guard lalu render.
Pohon presentasinya dipindahkan mekanis, bukan ditulis ulang. Seluruh SQL/ETL/
publikasi tetap di layanan asal. Import, path navigasi dinamis, `switch_page`,
`page_link`, patch target tes, fixture dan script pemeriksaan diperbarui. Dokumen
teknis existing menunjuk path aktif baru; tabel pemetaan ini sengaja menyebut
path lama. Bukti lama dalam folder screenshot/log tidak ditulis ulang.

## Verifikasi

- 19 modul UI dapat diimpor. 137 berkas Python dikompilasi tanpa error.
- 12 tes struktur/motion/aset/login dan 68 regresi database/UI lulus. Regresi
  mencakup guard halaman langsung, role tunggal/ganda, pencabutan akses,
  login/logout, filter/reset, drilldown/pagination/detail, halaman pimpinan,
  tiga tahap admin, idempotensi/rollback dan riwayat. Semua penulisan fixture
  menggunakan DB baru `bi_bmt_test_*`, bukan bi_bmt. Tidak menjalankan suite
  seluruh proyek. Loader unittest juga mengumpulkan kelas fixture yang diimpor
  oleh modul Beranda; jumlah 68 mengikuti hasil aktual, bukan perkiraan.
- Uji cache aset awal terhalang izin direktori temporer sandbox Windows;
  pemeriksaan itu diulang dengan izin yang sesuai dan lulus. Assertion tidak
  dilonggarkan. Warning missing ScriptRunContext berasal dari AppTest/bare mode.
- `scripts/check_structure_equivalence.py` membandingkan baseline lokal:
  14 fungsi lama serta dua pohon presentasi upload/metodologi identik secara AST.
- Chrome headless melalui **app.py asli** dan login Argon2id sintetis, port tes
  8534: 1366×768 DPR1, 1440×900 DPR1, 982×776 DPR1,25. Sebelum/sesudah masing-masing
  39 observasi: 11 halaman ditambah tahap 2/3 admin pada tiga viewport.
  URL, judul, font/ukuran, sidebar, logo, offset konten dan tautan dicatat identik;
  tidak ada overflow halaman. Filter/reset, logout/login dua role dan publikasi
  sintetis lulus. Detail riwayat/pencarian kosong/reset/sidebar diuji tambahan
  pada ketiga viewport setelah perapian import terakhir.

Bukti lokal sintetis: `docs/screenshots/role-structure/before/` dan `after/`.
`browser.json` mencatat URL/geometri; `actions.json` mencatat pemeriksaan terakhir;
`regression.log`, `equivalence.json` dan fingerprint tersimpan di folder induk.
Screenshot adalah capture viewport, bukan klaim setiap piksel identik. Jumlah
riwayat fixture berubah karena kandidat dibuat saat alur baseline; angka animasi
dapat tertangkap pada frame berbeda. CSS/JS/font tidak diubah oleh refactor.
Tidak ada pengujian ponsel, sesuai lingkup permintaan.

`.gitignore` hanya menambah path spesifik kredensial fixture. Pola pengguna yang
melindungi secret/raw/model tetap dipertahankan. Pemeriksaan `git check-ignore`
memastikan kredensial diabaikan dan kode baru tetap dapat di-track.

Menjalankan aplikasi tetap melalui `dev.cmd` atau peluncur existing. Mode runtime
tanpa code watcher memerlukan restart oleh operator untuk memuat struktur baru;
agent tidak menghentikan server pengguna. Tidak ada dependensi baru.

Pemeriksaan struktur ringan:

```powershell
.venv\Scripts\python.exe -m unittest tests.test_role_structure -v
```

Fixture/browser refactor tersendiri ada di `scripts/role_refactor_fixture.py` dan
`scripts/check_role_structure_browser.py`; jangan menimpa konfigurasi fixture
lama atau menganggapnya sebagai jalur autentikasi aplikasi. Laporan integritas
akhir berada di `integrity-after.json`; kredensial sementara dibersihkan setelah
pemeriksaan dan riwayat tes tidak dihapus.

Integritas akhir terkonfirmasi: digest bi_bmt dan seluruh hash terlindungi sama
dengan baseline (raw, dev.cmd, aset/CSS/JS/font, database/ETL/services). Kedua
akun browser fixture dinonaktifkan dan secret privat dihapus; server tes 8534
berhenti melalui marker miliknya sendiri. Tidak ada pekerjaan fungsional atau
verifikasi browser yang masih tertunda. Perubahan Git tetap belum di-stage;
penghapusan path lama dan direktori baru adalah hasil pemindahan yang disengaja,
bukan penghapusan implementasi. Tidak ada commit/push otomatis.
