# Refresh, sesi browser, dan perubahan UI otomatis

Koreksi launcher 2 November: eksekusi langsung `scripts/run_dashboard.py`
memerlukan root proyek pada `sys.path`, bukan hanya `chdir`. Root kini ditambahkan
sebelum import `src`. Tes subprocess tanpa PYTHONPATH mereproduksi error sebelum
perbaikan dan lulus sesudahnya; lima tes launcher lulus. Startup langsung pada
port pengujian 8559 berhasil, kemudian proses pengujian tersebut dihentikan.

Perbaikan 2 November 2026 mempertahankan desain, URL, layanan data, dan guard.

## Penyebab yang diperiksa

- Launcher sebelumnya memakai runtime tanpa pemantauan kode. Refresh browser
  tidak membuat proses tersebut memuat ulang modul Python yang sudah diimpor.
- Sesi hanya tersimpan pada koneksi WebSocket; refresh membuat sesi baru.
- Navigasi anonim tidak mendaftarkan URL halaman terlindungi. Deteksi `pages/`
  lama pada startup dingin juga dapat menampilkan modal native sebelum app berjalan.

## Menjalankan

```powershell
.\dev
```

Jalankan dari root proyek. Jika server lama masih berjalan, hentikan melalui
Ctrl+C di terminal milik Anda lalu jalankan perintah tersebut sekali. Tugas ini
tidak menghentikan server pengguna. Setelah itu simpan perubahan Python/CSS/JS;
mode pengembangan memantau sumber dan aset publik serta menjalankan rerun otomatis.
Pembaruan mengikuti pemrosesan Streamlit, bukan setiap penekanan tombol editor.

Mode runtime eksplisit:

```powershell
.venv\Scripts\python.exe scripts/run_dashboard.py --port 8501
```

Runtime memerlukan restart untuk perubahan kode. Kedua mode memakai `st.App.run`
resmi Streamlit 1.66.1 dan app.py yang sama. CORS/XSRF/TLS tetap mengikuti konfigurasi
Streamlit; kebijakan TLS database tidak berubah. `streamlit run app.py` langsung
masih dapat menjalankan UI, tetapi tidak menyediakan middleware cookie launcher.

## Batas sesi

Tiket server acak, cookie HttpOnly/SameSite Strict, rotasi login, grant sekali
pakai 30 detik, pemeriksaan Origin, idle 15 menit dan absolut 8 jam. Tidak ada
password/role pada cookie atau browser storage. Setiap guard memeriksa akun/role
database kembali. Restart server membuang tiket; refresh tidak memperpanjang
batas absolut. HTTP pemulihan sesi hanya untuk loopback; host lain memerlukan HTTPS.
State filter/upload bukan penyimpanan persisten dan dapat kembali ke awal saat
refresh. Sesi login dipertahankan, bukan seluruh isi session_state.

Koreksi login ulang: cookie browser stabil kini dipisahkan dari tiket autentikasi.
Binding tidak memulihkan identitas; logout tetap mencabut tiket login. Setup gagal
kembali ke formulir. Lihat [RELOGIN_FIX.md](RELOGIN_FIX.md) untuk reproduksi tab
yang sama, pengujian lintas role, dan cara bootstrap ulang setelah pembaruan.

`bmt_server/` menampung identitas kelas sesi, registry, dan limiter proses yang
harus bertahan terhadap pemuatan ulang modul UI. Folder ini tidak dipantau pada
mode pengembangan: perubahan kode server tersebut memerlukan restart. Data, dokumen,
fixture tes, dan lingkungan virtual juga dikecualikan dari source watching.
Ini mekanisme satu proses; bukan solusi sesi multi-worker atau lintas restart.
State administratif sementara, seperti berkas unggahan di memori, tidak ikut
dipertahankan saat refresh. Simpan/publikasikan hanya lewat tindakan eksplisit.

## Verifikasi

Tes terarah: 40 tes autentikasi/unit/HTTP/launcher/AppTest lulus pada database
terpisah; setelah tambahan uji restore-role, hot reload, dan port HTTPS, 22 tes
unit/HTTP/session/launcher lulus. Kompilasi modul yang berubah lulus.

Chrome melalui app.py asli, 982×776 CSS px DPR 1,25, menggunakan akun/database
sintetis pada port 8549: tiga refresh menjaga login dan URL Kualitas; penyimpanan
Python serta CSS memperbarui UI tanpa klik/rerun manual; role executive ditolak
pada URL admin; logout lalu refresh tetap keluar; admin Riwayat tetap masuk
setelah refresh. Polling browser menunggu dokumen baru dan script selesai sebelum
menyimpan file uji; file UI sementara dikembalikan ke byte semula.

Bukti lokal: `docs/screenshots/refresh-session/final/browser.json`, screenshot
`quality-after-refresh.png`, `python-live-save.png`, `css-live-save.png`,
`logout-refresh-login.png`, dan `admin-history-refresh.png`. Screenshot menggunakan
data sintetis. Pemeriksaan ini bukan pengujian sesi Chrome pengguna yang sudah ada.

Skrip terpelihara: `scripts/check_refresh_session.py`,
`scripts/refresh_session_fixture.py`, dan `scripts/run_refresh_session_tests.py`.
Tidak ada dependensi/skema baru; tidak ada perubahan Excel atau penulisan produksi.
Fingerprint `bi_bmt` dan 75 berkas terlindungi sama dengan baseline fixture.
Akun sintetis dinonaktifkan, berkas kredensial dihapus, server pengujian 8549
ditutup. Port 8501 tidak aktif saat diperiksa; server pengguna tidak dihentikan.
Pada Windows, penutupan WebSocket dapat mencatat ConnectionResetError Proactor;
pemeriksaan browser tetap selesai dan server keluar dengan status 0.
