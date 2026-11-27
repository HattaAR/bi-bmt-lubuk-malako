# Polish workspace admin dan pimpinan

Diselesaikan 29 Oktober 2026; melanjutkan pekerjaan 28 Oktober. Penyempurnaan
presentasi setelah refactor role, bukan perubahan susunan halaman atau aturan
bisnis. Refactor dan pemetaan path tetap dijelaskan di
[PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md).

## Acuan dan keputusan

Dasar: AGENTS.md, PRD.md, DESIGN.md, pasangan `screen.png`/`code.html` di
`references/pimpinan/` dan `references/admin/`. Komposisi Beranda serta alur
`unggah_file`, `periksa_data`, dan `terbitkan` dipertahankan. Video pengguna
`WhatsApp Video 2026-10-28 at 22.10.47.mp4` ditinjau melalui lima frame hasil
dekode browser; yang diterapkan adalah hierarki angka, permukaan tenang, dan
pengurangan dekorasi. Tidak menyalin branding, tema gelap, atau angka contoh.
Hallmark tidak tersedia; tidak memasang skill maupun dependensi.

Token bersama berada di `assets/css/workspace.css`, dimuat melalui
`src/ui/shared/design.py` dalam panggilan stylesheet yang sudah ada. Token
primitive → semantic → component menyatukan Inter lokal, permukaan putih,
kanvas hijau netral, teks, border, radius panel 12 px, spacing, tombol utama,
dan fokus keyboard. Selector hanya berlaku pada workspace terautentikasi;
login tidak termasuk. Tidak ada komponen, observer, query, atau animasi baru.

Panel statis memakai border tipis tanpa shadow. Bayangan modal/dropdown tetap
berguna dan dipertahankan. Gradasi indikator slider simulasi tetap menunjukkan
posisi pilihan, bukan dekorasi. Warna kolektibilitas, warning, dan status yang
bermakna tidak disamakan dengan warna teks netral.

## Per halaman

| Halaman | Penyempurnaan presentasi |
|---|---|
| Beranda | Kartu outstanding hijau solid; angka menjadi fokus; ikon 16 px tanpa kotak; jumlah kontrak sebagai metadata tenang; NPF netral tanpa penilaian otomatis; tiga kartu dan komposisi tetap. |
| Kualitas Portofolio | Panel NPF dan dua komposisi tetap; tipografi, border, dan permukaan konsisten tanpa shadow statis. |
| Pemantauan & Prioritas | Filter, daftar/detail, badge kategori, dan tabel tetap; warna teks dan pembatas lebih konsisten. |
| Konsentrasi Portofolio | Ringkasan, treemap, dan tabel tetap; area proporsional, warna kategori, sorotan, dan drilldown dipertahankan. |
| Portofolio Marketing | Dot plot, pilihan metrik, dan tabel tetap; permukaan lebih tenang dan teks pendukung lebih jelas. |
| Analisis Historis | Hierarki judul/panel konsisten; kondisi historis belum tersedia tetap tanpa angka buatan. |
| Simulasi Jadwal | Input, hasil, alternatif, dan jadwal tetap; tombol utama mengikuti token bersama; asumsi pokok saja dan slider fungsional dipertahankan. |
| Riwayat & Tren | Permukaan dan keterbacaan diperbaiki; keadaan tren belum tersedia serta syarat tanggal posisi tetap. |
| Model & Metodologi | Tab, tabel, dan expander tetap; border dan teks netral konsisten, tanpa mengisi metrik yang tidak tersedia. |
| Admin — tiga tahap | Tahap aktif paling jelas; tahap terkunci menjelaskan prasyarat dan tidak menyerupai tombol; badge workspace/wajib yang berulang dihapus; warning, tanggal unknown, dan konfirmasi eksplisit tetap. |
| Admin — Riwayat Unggahan | Ikon sumber tanpa tile dekoratif; badge aktif memakai hijau dengan kontras memadai; tabel/detail dan metadata tetap. |

Caption native sebelumnya memiliki opacity 0,6 pada container. Workspace kini
menggunakan opacity 1, termasuk caption pada portal dialog, agar warna teks
yang sudah dipilih tidak kembali menjadi terlalu pucat. Placeholder aktif
memakai warna muted yang terbaca; kontrol nonaktif tetap dibedakan.

## File implementasi

- Baru: `assets/css/workspace.css`, `src/ui/shared/design.py`.
- Komponen: `src/ui/executive/layout.py`, `src/ui/executive/home.py`,
  `src/ui/admin/layout.py`, `src/ui/admin/upload.py`.
- CSS yang dikonsolidasikan: `executive.css`, `admin.css`, `admin_history.css`,
  `portfolio_quality.css`, `monitoring.css`, `concentration.css`, `marketing.css`,
  `historical.css`, `simulation.css`, `history_trends.css`, `methodology.css`.
- Dokumen: `DESIGN.md`, dokumen ini, catatan lanjutan di
  `PROJECT_STRUCTURE.md`, dan rencana `2026-10-28-workspace-polish.md`.

Perubahan pemindahan file/import pada diff Git berasal dari refactor sebelumnya.
Kontrak polish membandingkan source sebelum polish, bukan menganggap seluruh
diff lokal sebagai pekerjaan tahap ini. Seluruh perubahan lokal dipertahankan.

## Verifikasi yang dijalankan

| Pemeriksaan | Hasil dan bukti |
|---|---|
| Tes terarah utama | 17 lulus, 18,245 detik; `docs/screenshots/ui-polish/tests.log`. Mencakup struktur/import/URL, motion, login, filter/reset Beranda dan Kualitas, tab metodologi, invalidasi input admin, guard/logout, serta riwayat/detail. |
| Empat tes kontrol tambahan | 4 lulus, 14,982 detik; `controls-tests-final.log`. Simulasi hitung/reset/akses, Konsentrasi kontrol/filter, Marketing reset/akses/error, Riwayat & Tren guard/kondisi belum tersedia. Log percobaan sebelumnya tidak selesai; hanya empat tes ini diulang. |
| Browser sebelum/sesudah | Masing-masing 39 tampilan melalui `app.py` asli dan login normal sintetis: sembilan halaman pimpinan, riwayat admin, serta tiga tahap upload × tiga viewport. `before/browser.json`, `after/browser.json`. |
| Viewport | 1366×768 DPR 1; 1440×900 DPR 1; 982×776 CSS px DPR 1,25. Tanpa zoom/scale CSS. |
| Inter, kontras, fokus | Font platform Inter kustom terkonfirmasi; 486 sampel teks lolos, minimum 5,21:1; enam pemeriksaan fokus keyboard nyata. Sampel mencakup caption dan placeholder aktif. Ini bukan sertifikasi aksesibilitas seluruh aplikasi. |
| Navigasi/overflow | Semua route dan tautan sebelum/sesudah sama; sidebar/logo terlihat, tidak ada overflow horizontal main. Login/logout dan filter/reset pimpinan lulus. |
| Dialog terakhir | Setelah penyesuaian caption portal, detail riwayat, pencarian kosong/reset, dan sidebar buka/tutup lulus pada tiga viewport; `after/actions.json`. Screenshot dialog diperiksa secara visual. |
| Kontrak kode | `contracts.json`: key widget, URL/tautan, dan viewport sama; renderer data Beranda identik secara AST; hanya empat modul presentasi di atas berubah dari baseline polish. |
| Kompilasi | 37 file Python pada pages/UI/app dan utilitas terkait berhasil dikompilasi; `git diff --check` bersih. |
| Integritas/cleanup | `integrity-after.json`: digest bi_bmt dan semua hash terlindungi sama; mencakup raw Excel, dev.cmd, app/auth, database/ETL/services, login.css, motion, JS, font, dan gambar. `completion.json` mengonfirmasi baca-saja kedua akun sintetis nonaktif, file rahasia tidak ada, port 8535 tertutup, dan utilitas yang dipelihara tidak diabaikan Git. Server tugas dihentikan melalui stop marker miliknya. |

Seluruh penulisan fixture/tes menggunakan database khusus pengujian. Tidak ada
pemuatan atau publikasi produksi. Browser upload melakukan validasi, pemuatan
kandidat eksplisit, dan preview pada database sintetis; polish tidak mengubah
layanan ETL/publikasi. Tes AppTest kontrol dibedakan dari inspeksi Chrome.

## Bukti visual dan utilitas

Semua path bukti relatif terhadap `docs/screenshots/ui-polish/`:

- Beranda: [sebelum](screenshots/ui-polish/before/home-1440.png) →
  [sesudah](screenshots/ui-polish/after/home-1440.png).
- Admin Unggah: [sebelum](screenshots/ui-polish/before/admin-upload-1-1440.png) →
  [sesudah](screenshots/ui-polish/after/admin-upload-1-1440.png).
- [Periksa Data, 982 CSS px](screenshots/ui-polish/after/admin-upload-2-982.png),
  [Terbitkan](screenshots/ui-polish/after/admin-upload-3-1440.png),
  [detail riwayat](screenshots/ui-polish/after/admin-history-detail-982.png).
- Screenshot halaman lain dan tiga viewport berada di `before/` dan `after/`.
  Frame video acuan berada di `video/`.

Utilitas yang perlu dipelihara berada di `scripts/`, tidak di folder bukti yang
diabaikan Git: `polish_fixture.py`, `check_workspace_polish.py`,
`check_polish_contracts.py`, dan `inspect_polish_reference.py`; runner memakai
kembali `role_refactor_fixture.py`, `check_role_structure_browser.py`, dan
helper browser yang sudah ada. Konfigurasi fixture lama tidak ditimpa.
`docs/screenshots/ui-polish/apply_css.py` adalah arsip transformasi sekali pakai,
bukan utilitas runtime atau langkah verifikasi. Jangan menjalankannya kembali;
CSS final di `assets/css/` adalah sumber yang dipelihara.

Baseline source, fingerprint, screenshot, serta hasil tes sengaja merupakan
artefak lokal yang diabaikan Git. Pemeriksaan kontrak memerlukan baseline lokal
tersebut. Untuk verifikasi baru gunakan fixture baru dan simpan bukti sebelum
mengedit; jangan menimpa fixture/baseline atau membuat kembali akun yang sudah
dinonaktifkan. Tidak ada secret di script maupun laporan.

## Batas verifikasi dan cara melihat

Screenshot memakai data sintetis, bukan angka portofolio BMT. Komposisi utama
ditinjau secara visual; screenshot berupa viewport, bukan bukti semua bagian
panjang dalam satu gambar. Tidak ada pengujian ponsel sesuai lingkup. Perubahan
ini tidak mengukur peningkatan performa atau mengklaim transisi lebih cepat.
Source animasi tetap sama dan tes motion lulus; rekaman seluruh animasi tidak
diulang karena tidak berubah. Tidak ada pemeriksaan yang masih tertunda dalam
lingkup polish ini; keterbatasan data historis/tren/model sebelumnya tetap.

Dari root proyek, jalankan seperti biasa dengan `dev.cmd` (tidak diubah), atau:

```powershell
.\.venv\Scripts\python.exe scripts/run_dashboard.py
```

Buka `http://127.0.0.1:8501`, login dengan akun sendiri dan periksa Beranda atau
Unggah & Validasi Data. Mode runtime tidak memantau perubahan kode/aset;
restart proses aplikasi milik sendiri sekali agar source dan cache aset baru
termuat, lalu muat ulang browser. Agent tidak menghentikan server pengguna.
Tidak ada commit/push atau dependensi baru.
