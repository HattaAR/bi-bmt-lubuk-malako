# Tampilan login BI BMT

Implementasi mengikuti empat gambar referensi desain UI dari pengguna,
DESIGN.md, serta identitas halaman pimpinan existing. Autentikasi tidak diubah.

- [x] Baca panduan, referensi desain UI, logo, dokumentasi versi Streamlit,
  dan alur login/tests existing.
- [x] Bentuk shell dua panel, form native 380 px, logo lokal, footer,
  status dengan ruang tetap, serta CSS khusus login.
- [x] Rekonstruksi tiga grafik statis tanpa data portofolio, nominal,
  persentase, atau kontrol dekoratif yang menyerupai interaksi.
- [x] Uji halaman anonim tanpa akses database dan regresi autentikasi
  memakai database khusus pengujian.
- [x] Periksa browser desktop 1366×768/1440×900, layar sempit, fokus,
  visibilitas password, status gagal/loading, dan overflow; simpan screenshot.
- [x] Verifikasi kompilasi, isolasi CSS setelah login, dan fingerprint produksi.
- [x] Dokumentasikan hasil nyata dan keterbatasan.

## Hasil

- Suite lengkap: 101 tes lulus dalam 42,830 detik, tanpa skip; seluruh tes
  database menggunakan `bi_bmt_test_login_ui_20261023_01` atau database anak
  khusus tes. Fingerprint semua 14 tabel produksi tetap sama dengan awal
  pekerjaan; sumber Excel cocok dengan hash tersimpan.
- Chrome headless/CDP: tidak ada overflow pada 1366×768, 1440×900, 390×844;
  form desktop 380 px, margin 20 px. Tiga grafik terlihat dan tidak saling
  menutupi judul/area grafik. Panel ilustrasi tersembunyi pada layar sempit.
- Urutan fokus dan kontrol tampil/sembunyikan password diuji di browser.
  Loading/error diuji melalui fixture tanpa database: pergeseran form 0 px,
  password dibersihkan. Browser hanya meminta host lokal, tanpa CDN.
- Kompilasi Python berhasil. CSS hanya dirender pada login; guard CSS tidak
  aktif setelah root login dihapus. Regresi AppTest memeriksa hasil halaman
  setelah login tidak memuat CSS tersebut.
- Kedua server uji pada port 8517/8518 dihentikan; probe socket memastikan
  kedua port tertutup. Saat Ctrl+C runtime asyncio Windows mencatat
  `ConnectionResetError` pada penutupan koneksi; tidak ada perubahan runtime
  atau dependensi aplikasi untuk menangani pesan shutdown tersebut.
- Screenshot: `docs/screenshots/login/login-1366x768.png`,
  `login-1440x900.png`, `login-390x844.png`; status pada subfolder `feedback/`.
  Geometri dan pemeriksaan otomatis dicatat di `browser-checks.json`.
- Tidak ada perubahan pada autentikasi/otorisasi, skema, akun nyata, ETL,
  publikasi, KPI, atau Excel. Uji browser tidak memakai akun nyata.

## Berkas

- `src/auth/ui.py`, `src/auth/login_presentation.py`.
- `assets/css/login.css`, `assets/login/illustration.html`.
- Dua WOFF2 lokal, dua lisensi OFL, dan `assets/fonts/README.md`.
- `tests/test_auth_ui.py`, `tests/test_login_presentation.py`,
  `tests/login_visual_fixture.py`.
- `scripts/check_login_visual.py`, screenshot dan JSON hasil browser.
- `DESIGN.md`, `docs/AUTHENTICATION.md`, rencana ini.

Batas pemeriksaan: Chrome headless dan inspeksi screenshot, bukan audit
pembaca layar atau pengujian Safari/Firefox/password manager eksternal.
