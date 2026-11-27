# Admin — Riwayat Unggahan

Halaman `pages/admin/history.py` memakai referensi desain UI pasangan
`references/admin/riwayat_unggahan_admin/{screen.png,code.html}`, sidebar admin
existing, dan font Inter lokal. Buka **Riwayat Unggahan** setelah login admin.
Tombol **Unggah Data Baru** kembali ke alur Unggah → Periksa → Terbitkan.
Peluncur existing `dev.cmd` tidak diubah; mode runtime perlu restart oleh operator
untuk memuat perubahan kode. Implementasi ini tidak menghentikan server pengguna.

## Redesign putih–teal — 31 Oktober 2026

Marker `admin_history_redesign` mengaktifkan gaya yang sama dengan Unggah &
Validasi. Shell opt-in kini berada di `assets/css/admin_modern_shell.css`;
kedua halaman memakai aset tersebut, sedangkan login/pimpinan tidak berubah.
CSS riwayat dikonsolidasikan pada `assets/css/admin_history.css`.

- Sumber dashboard diringkas; tabel menjadi fokus. Toolbar menggabungkan
  pencarian, jenis, status, urutan dan reset tanpa mengubah key atau perilakunya.
- Ringkasan di atas tabel mencakup seluruh hasil filter. Jumlah terbitan
  mencakup versi aktif; angka tersebut tidak dijumlahkan sebagai kelompok unik.
- Tanggal unggah dan publikasi diberi label berbeda; posisi tetap mengikuti
  status tersimpan, tanpa fallback tanggal. Metadata kosong tidak menjadi nol.
- Tabel mempunyai region fokus/scroll horizontal internal pada lebar sempit.
  Seluruh kolom tetap tersedia. Penggunaan dashboard tetap berasal dari pointer.
- Dialog native `medium` (maksimal 750 px) menampilkan identitas anonim/sumber,
  tanggal/cakupan, warning/penghambat, rekonsiliasi tersimpan dan publikasi.
  Nominal JSON tersimpan diformat sebagai rupiah; nilai tidak terbaca tetap
  tidak tersedia. Tidak menghitung ulang rekonsiliasi atau membuka Excel.
- Detail hanya dibaca saat dibuka; fingerprint/aturan dibentuk saat expandernya
  dibuka. Penutupan tombol maupun Escape mempertahankan state daftar.
- Kemunculan panel/dialog memakai CSS 220–240 ms; tidak ada animasi berantai
  pada baris, controller/observer/timer tambahan atau penundaan data.
  Reduced-motion menonaktifkan transisi. Penutupan tetap mekanisme native.

Inspeksi menemukan header transparan Streamlit menutup area klik tombol kanan.
Hit-test menunjuk `stHeader`; shell opt-in melewatkan pointer pada area header
kosong, sambil mempertahankan interaksi tombol native pembuka sidebar. Regresi
Upload/sidebar dan isolasi login/pimpinan diperiksa setelah perbaikan ini.

### Verifikasi redesign

16 tes unik lulus: 15 repository/guard/UI/regresi Upload sebelumnya dalam tugas
ini dan satu tes nominal tersimpan. Dua tes AppTest riwayat serta tes nominal
diulang setelah perubahan detail (3/3 lulus); suite tidak diulang seluruhnya.
Kompilasi dan pemeriksaan whitespace diff lulus.

Browser Chrome melalui app.py asli, akun/database sintetis dan port 8548:
1366×768, 1440×900, 982×776 DPR 1,25. Mencakup pencarian/kombinasi/reset,
sort/pagination, 13 versi tanpa duplikasi kamus/multi-sheet, ringkasan penuh,
status ready/lama/aktif, unknown/kosong, lazy detail, klik ganda, penutupan
tombol/Escape dan state halaman. Inter lokal dikonfirmasi melalui platform
fonts; fokus teal 2 px dan scroll keyboard diperiksa. Kontras teks aktif:
151 sampel daftar minimum 4,9798:1; 31 sampel modal minimum 5,9941:1.
Kontrol disabled tidak dihitung sebagai teks aktif.

Bukti final (data sintetis, diabaikan Git):
`docs/screenshots/admin-history-redesign/final/`:

- `browser.json`: alur fungsi, sidebar, keyboard/kontras dan isolasi awal.
- `visual-final.json` + `history-{width}-{full,viewport}.png`: daftar final.
- `detail-final.json` + `detail-current-{width}-final.png` dan
  `detail-publication-{width}-final.png`: modal final, nominal, font dan posisi.
- `empty-1440.png`: hasil pencarian kosong.
- `edges-final.json`: klik ganda/Escape, kontras modal, regresi Upload/sidebar
  tiga viewport serta logout/login lintas role setelah koreksi header.

Utilitas dipelihara di `scripts/admin_history_redesign_fixture.py`,
`scripts/check_admin_history_redesign.py` dan
`scripts/run_admin_history_redesign_tests.py`; bukan hanya di folder bukti.
Fixture menolak menimpa konfigurasi/baseline. Semua penulisan hanya DB
`bi_bmt_test_*`; akun sintetis dinonaktifkan dan secret dihapus saat finalisasi.
Database/riwayat tes tetap dipertahankan. Lihat `integrity-after.json` untuk
perbandingan produksi, raw dan sumber terlindungi terhadap baseline tugas.
Finalisasi lulus: digest bi_bmt, Excel raw, dev.cmd dan sumber terlindungi lain
identik dengan baseline. Command/PID server 8548 diverifikasi sebelum marker
shutdown; port ditutup, kedua akun fixture nonaktif, dan secret dihapus.
`.gitignore` tetap dan kode/tes utilitas tidak diabaikan Git.

Untuk melihat hasil gunakan `.\dev`, login admin, lalu **Riwayat Unggahan**.
Mode runtime perlu restart oleh operator untuk memuat perubahan kode; server
pengguna tidak dihentikan. Ini verifikasi headless sintetis, bukan UAT BMT.
Modal panjang memakai scroll native; tabel lebar memakai scroll internal.
Hapus, rollback, unduh sumber, publikasi ulang dan riwayat gagal yang tidak
tersimpan tetap tidak tersedia. Tidak melanjutkan model/historis/tren.

## Sumber dan grain

- Satu baris adalah satu `dataset_versions` jenis active, historical, atau
  transactions yang benar-benar tersimpan. Versi draft tanpa berkas tetap dapat
  muncul dengan metadata berkas/pengunggah belum tercatat.
- `dataset_sources`/`source_files` diagregasikan sebelum join; beberapa berkas
  atau sheet tidak menambah jumlah versi. Versi kamus dan hubungan
  `reference_dictionary` tidak menjadi unggahan pembiayaan tersendiri.
- Kandidat ready belum diterbitkan. Publikasi berasal dari `dataset_publications`;
  status **Digunakan dashboard** hanya berasal dari `current_publications`.
  Filter **Pernah diterbitkan** memilih versi terbitan yang bukan pointer saat ini;
  **Seluruh terbitan** mencakup terbitan lama dan aktif.
- Waktu unggah menggunakan waktu sumber utama paling awal bila satu versi punya
  beberapa sumber. Waktu itu adalah waktu berkas tercatat, bukan waktu pembuatan
  ulang versi. Waktu MySQL UTC ditampilkan sebagai WIB. Tanggal posisi, ekspor,
  unggah, pembuatan versi, dan publikasi tetap terpisah; tidak ada fallback tanggal.
- Pembaca menggunakan transaksi REPEATABLE READ READ ONLY. Pointer, hasil filter,
  ringkasan, dan pagination dibaca dalam satu snapshot. Tidak ada cache identitas,
  role, atau hasil riwayat. Guard admin diperiksa sebelum dan sesudah pembacaan.

## Kontrol dan detail

Pencarian literal nama laporan/berkas, jenis, status, reset, urutan unggahan
terbaru/terlama atau nama A–Z, dan ukuran halaman 5/10/25/50 tersedia. Setiap urutan
mempunyai ID versi sebagai pemecah nilai sama. Ringkasan mencakup seluruh hasil
filter; panel sumber dashboard tetap menunjukkan pointer global, bukan kandidat
hasil filter. Perubahan filter/ukuran/urutan mengembalikan halaman pertama.

**Lihat Detail** memakai trigger CCv2 berisi ID saja. ID divalidasi terhadap baris
yang disajikan, lalu layanan membaca ulang dengan guard admin dalam snapshot
baru. Dialog native Streamlit menampilkan metadata, temuan dan dampak warning,
rekonsiliasi tersimpan, serta publikasi/pengguna yang benar-benar tercatat.
Rekening mentah dalam pesan disamarkan; lokasi server berkas tidak dikirim ke UI.
Detail tidak dibaca saat halaman/filter dibuka. Maksimal 100 temuan rinci,
penghambat dahulu, dengan jumlah total seluruh temuan tetap ditampilkan.

Rekonsiliasi berasal dari marker `RECONCILIATION_PASSED` tersimpan, bukan hasil
rekonsiliasi baru. Bila tidak ada, UI menyatakan tidak tercatat. Halaman tidak
membaca Excel, menghitung ulang fakta, menjalankan ETL, atau menerbitkan data.
Kegagalan yang rollback dan tidak disimpan tidak direkayasa sebagai riwayat.
Hapus, rollback, unduh sumber, dan terbitkan ulang tidak tersedia di halaman ini.

## Verifikasi 28 Oktober 2026

14 tes terarah unik lulus dalam beberapa eksekusi: 10 repository/guard MySQL,
2 AppTest riwayat, dan 2 regresi autentikasi (admin navigation/logout dan guard
halaman langsung). Dua tes UI diulang setelah penyambungan kontrol berubah;
suite ETL/publikasi yang tidak diubah tidak dijalankan ulang.

Cakupan: satu versi tanpa duplikasi kamus/multi-sheet, status ready/lama/aktif,
pencarian literal, filter/halaman/urutan deterministik, unknown/kosong, detail
tanpa file, batas temuan, READ ONLY yang menolak UPDATE, perubahan pointer
bersamaan tanpa snapshot campur, penolakan executive, error DB tanpa detail
koneksi, serta detail tidak dibaca sebelum dibuka.

Browser Chrome headless melalui **app.py asli**, login Argon2id normal dan
database sintetis terpisah, port 8532: 1366×768 DPR1, 1440×900 DPR1, dan
982×776 DPR1,25. Filter/kombinasi/reset, sort, page size/pagination, detail
warning/unknown, current vs ready, sidebar buka/tutup, kembali ke Unggah,
logout tanpa offset kiri, login executive tanpa navigasi admin diperiksa.
AppTest bukan pengganti pemeriksaan visual; keduanya dilakukan terpisah.

Bukti lokal (sintetis, diabaikan Git):
`docs/screenshots/admin-history/final/` berisi `history-{width}-full.png`,
`history-{width}-viewport.png`, dialog detail, regresi login/pimpinan,
`target-history-{width}-full.png`, dan `browser.json` berisi ukuran/font aktual.
Inter-ExtraBold benar-benar termuat (CSS platform fonts), judul 30px desktop,
24px pada 982px; radius panel 16px, sidebar 240px, tanpa overflow halaman.

Perbedaan visual: kontrol native Streamlit, modal detail native menggantikan
drawer kanan HTML, footer memiliki sort dan ringkasan tambahan, jumlah baris
mengikuti data nyata (fixture 13 versi, bukan tiga contoh). Pada 982px kontrol
dibungkus dan tabel scroll di dalam wadah. Referensi HTML memakai Plus Jakarta
Sans untuk beberapa heading; aplikasi mempertahankan Inter bersama. Capture
referensi offline memakai font ikon Material Rounded lokal sebagai pengganti
Outlined. Tidak ada label Data ilustrasi atau angka contoh dalam aplikasi.

Menjalankan tes terkait (hanya DB `bi_bmt_test_*`):

```powershell
$env:BI_BMT_MYSQL_TESTS='1'
$env:BI_BMT_TEST_DB='bi_bmt_test_auth_ui'
.venv\Scripts\python.exe -m unittest tests.test_upload_history tests.test_upload_history_ui -v
.venv\Scripts\python.exe -m unittest tests.test_auth_ui.AuthUITests.test_admin_navigation_actions_and_logout tests.test_auth_ui.AuthUITests.test_direct_page_execution_has_its_own_guard -v
```

Fixture `scripts/admin_history_fixture.py prepare` menolak menimpa konfigurasi
yang sudah ada, membuat DB baru dari skema dan metadata sintetis tanpa fakta/
Excel produksi. `serve` menjalankan app.py asli dengan DB tersebut pada port
terpisah. Kredensial ditulis ke berkas privat yang diabaikan Git dan dibersihkan
setelah verifikasi; jangan mencetak atau memasukkan isinya ke dokumentasi.

Hasil integritas akhir: digest isi 14 tabel bi_bmt, tujuh hash Excel raw, dan
hash file terlindungi (dev.cmd, app.py, alur unggah, layanan publikasi, CSS bersama,
login/pimpinan) identik dengan baseline. Tidak ada perubahan skema. Kedua akun
browser sintetis sudah dinonaktifkan dan berkas kredensial privat dihapus;
artefak teks tidak memuat username/password fixture. Server tes 8532 berhenti
melalui marker miliknya sendiri. Riwayat/database tes dipertahankan tanpa DROP
atau penghapusan kandidat/publikasi.

File implementasi: `src/database/upload_history.py`, `src/auth/admin_actions.py`
(dua layanan baca ber-guard), `src/ui/admin/history.py`, `pages/admin/history.py`,
`assets/css/admin_history.css`, `assets/js/history_table.js`. Pengujian/alat:
`tests/upload_history_fixture.py`, `tests/test_upload_history.py`,
`tests/test_upload_history_ui.py`, penyesuaian assertion/path database pada
`tests/test_auth_ui.py`, `scripts/admin_history_fixture.py`,
`scripts/check_admin_history_browser.py`, `scripts/finalize_admin_history_check.py`.
`.gitignore` menambahkan berkas kredensial privat. Dokumen ini, rencana kerja,
dan tautan status di `docs/ADMIN_UPLOAD.md` diperbarui.
