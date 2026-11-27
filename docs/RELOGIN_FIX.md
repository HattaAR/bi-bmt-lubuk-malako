# Logout → login ulang, 2 November 2026

## Penyebab terbukti

Reproduksi menggunakan `scripts/run_dashboard.py` development, `st.App.run`,
middleware/endpoint sesi yang sama dengan `.\dev`, dan app.py asli. Akun serta
database sintetis terpisah berada di port 8551. Tidak memakai bypass login.

Login pertama diterima. Pada tab yang sama, logout lalu login kedua ditolak.
Jejak endpoint menunjukkan grant ada, tetapi cookie tidak cocok dengan binding
grant; penukaran mengembalikan HTTP 403. Tidak ada cookie/token/password atau
hashnya dicetak pada jejak.

`st.context.cookies` mengikuti handshake WebSocket, bukan cookie HTTP terkini.
Login pertama merotasi cookie HTTP, sementara WebSocket masih menyimpan cookie
awal. Grant login berikutnya terikat nilai awal tetapi request HTTP mengirim
cookie hasil rotasi. Ini penyebab mismatch, bukan bukti cache browser rusak.
Cabang gagal kemudian membersihkan sesi dan `st.stop()` pada alert saja, sehingga
pengguna tidak mempunyai formulir untuk masuk kembali.

Uji lintas role juga membuktikan URL role sebelumnya dapat bertahan setelah
login baru; akun baru diarahkan ke route penolakan, bukan workspace yang sesuai.

## Perbaikan terarah

- Pisahkan cookie `bmt_browser_<port>` yang stabil dari tiket autentikasi
  `bmt_session_<port>` yang dirotasi. Cookie browser hanya mengikat grant ke
  browser, tanpa identitas/role dan tidak pernah dipakai untuk restore sesi.
- Keduanya host-only, HttpOnly, SameSite Strict, Secure ketika HTTPS. HTTP hanya
  didukung pada loopback. Grant tetap acak, sekali pakai, 30 detik, dan POST
  wajib Origin yang sama. Tiket lama dicabut oleh logout; GET menghapus cookie
  autentikasi yang sudah tidak dikenal, tanpa menjadikannya sesi baru.
- Middleware menandai handshake WebSocket server untuk mewajibkan setup cookie
  pada launcher asli. Cookie binding yang hilang tidak dapat melewati setup.
- Key komponen setup berbeda per grant agar hasil ready/error percobaan lama
  tidak digunakan untuk percobaan baru. Tidak ada sleep, retry otomatis,
  browser storage, atau pelonggaran pemeriksaan endpoint.
- Kegagalan mencabut konteks/grant, kemudian rerun ke formulir login dengan pesan
  generik. Tautan "Muat ulang formulir masuk" tersedia untuk bootstrap ulang
  cookie bila diperlukan. Link hanya pada keadaan gagal; desain normal tetap.
- Setelah login baru dan setup selesai, URL yang tidak diizinkan untuk role baru
  dialihkan menggunakan `st.switch_page` ke halaman role yang tersedia. Refresh
  dan akses langsung tetap memakai guard biasa, bukan pengalihan yang memberi izin.

Argon2id, limiter, role/status aktif, idle 15 menit, maksimum 8 jam, layanan data,
TLS, desain normal, KPI, ETL, serta publikasi tidak diubah.

## Verifikasi yang dijalankan

- Tes regresi baru terlebih dahulu gagal untuk mismatch cookie dan jalur gagal
  yang berhenti di alert. Tes lintas role juga gagal sebelum pengalihan diperbaiki.
- `scripts/run_relogin_tests.py`: 49 tes lulus pada database khusus pengujian,
  meliputi autentikasi, guard, pencabutan role, sesi, navigasi dan launcher.
- `scripts/run_relogin_tests.py --focused`: 19 tes lulus, termasuk empat tambahan
  setelah regresi di atas. Cakupan tumpang tindih, bukan 68 tes unik.
- Browser Chrome 1366×768 melalui app.py asli: login pimpinan lalu lima siklus
  logout/login pada tab yang sama tanpa menghapus cookie; admin → pimpinan dan
  pimpinan → admin; dashboard/halaman tujuan benar-benar dimuat.
- Refresh autentikasi, URL /pimpinan, penolakan URL admin, Back setelah logout,
  serta Back lintas dokumen diperiksa. Role sintetis dicabut pada DB tes setelah
  pemulihan cookie dan akses ditolak; role fixture dikembalikan dalam finally.
- Request /bmt/session diblokir melalui browser untuk menguji kegagalan nyata
  fetch. Formulir/pesan generic muncul, password kosong, dashboard tidak dirender.
  Setelah blok dibuka, login baru berhasil tanpa menghapus cookie.
- Unit HTTP memeriksa Origin salah, binding hilang/tidak cocok, replay grant,
  kedaluwarsa, logout, cookie flags dan larangan HTTP non-loopback. Kompilasi lulus.

Artefak lokal: `docs/screenshots/relogin-fix/before.json`, `endpoint.jsonl`,
`after.json`, `safety.json`, `tests.json`, dan `tests-focused.json`. Screenshot
`reproduced.png` merekam bug sebelum perbaikan; `recovered-executive.png`,
`setup-failure-login-recovery.png`, `same-tab-admin.png`, `revoked-back-login.png`
menunjukkan hasil sintetis. Polling harness menunggu komponen aktual dan run baru,
karena status Python selesai/sidebar saja belum membuktikan dashboard siap.

## Memakai hasil

Restart sekali pada terminal server milik pengguna, karena middleware/endpoint
dibuat saat proses server mulai:

```powershell
# Ctrl+C pada terminal aplikasi, kemudian dari root proyek:
.\dev
```

Muat ulang tab sekali agar cookie binding baru terpasang. Tidak perlu menghapus
cookie. Setelah itu logout/login biasa tidak memerlukan refresh. Restart server
tetap mengakhiri sesi server; deployment multi-worker/lintas restart belum didukung.
HTTPS di luar loopback masih memerlukan konfigurasi deployment yang sesuai.

Ini verifikasi fixture, bukan penggunaan akun produksi atau sesi Chrome pengguna.
Tidak ada perubahan skema, dependensi, KPI, data/akun produksi, Excel raw atau dev.cmd.
Fingerprint akhir `bi_bmt` dan 75 berkas terlindungi cocok dengan baseline;
akun sintetis dinonaktifkan dan kredensial dihapus. Proses pengujian 8551 milik
tugas ditutup; server pengguna tidak dihentikan. Peringatan transport Proactor
Windows ketika browser pengujian ditutup terpisah dari hasil aplikasi/endpoint.
