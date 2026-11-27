# Refresh, live UI dan sesi browser

- [x] Diagnosis launcher runtime, sesi WebSocket dan navigasi anonim.
- [x] Launcher public st.App + middleware/route resmi; dev.cmd memakai --dev.
- [x] Sesi server bounded dengan cookie HttpOnly/SameSite Strict, rotasi login,
  grant sekali pakai terikat cookie/origin. Tanpa password/role browser storage.
- [x] Restore sebelum navigasi, live guard/expiry/revocation/logout dipertahankan.
- [x] Alias URL anonim hanya merender login; tidak mengeksekusi modul terlindungi.
- [x] Unit/HTTP, guard/navigasi, browser app.py nyata dan live file save.
- [x] Dokumentasi, fingerprint produksi/raw, cleanup fixture dan server sendiri.

Tidak menambah dependensi/skema atau mengubah layanan data. st.App adalah API
ASGI publik Streamlit 1.66.1; server tersebut sudah memakai Uvicorn/Starlette.
Cookie non-Secure hanya pada loopback HTTP, HTTPS diperlukan untuk host lain.
Sesi proses hilang setelah restart server; idle 15 menit/absolut 8 jam tetap.
Tidak menghentikan server pengguna. Perubahan dev.cmd diotorisasi kebutuhan
baru live editing; runtime eksplisit tetap tersedia tanpa source watcher.

Selesai diverifikasi 2 November 2026. Bukti dan batasan: docs/REFRESH_SESSION.md.
40 tes regresi dan 22 tes fokus setelah tambahan kasus lulus (cakupan tumpang
tindih, bukan 62 tes unik). Chrome 982×776 DPR 1,25: delapan pemeriksaan lulus.
Fingerprint produksi dan 75 berkas terlindungi cocok; kredensial dihapus dan
akun sintetis dinonaktifkan. Server fixture 8549 ditutup lewat marker miliknya.
8501 tidak memiliki listener saat pemeriksaan; sesi Chrome pengguna belum diuji.
