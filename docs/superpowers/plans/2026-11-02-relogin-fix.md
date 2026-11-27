# Logout → login ulang

- [x] Reproduksi tab sama melalui launcher dev/middleware asli; status endpoint.
- [x] Uji regresi gagal sebelum perbaikan; binding tetap terlindungi.
- [x] Perbaiki lifecycle cookie/grant dan jalur pulih ke formulir login.
- [x] Lima siklus, lintas role, refresh/direct/Back, endpoint gagal dan pulih.
- [x] Tes guard/revocation, dokumentasi, integritas produksi/raw dan cleanup.

Tidak mengubah desain, data produksi, Excel, ETL, KPI, atau publikasi.

Selesai 2 November 2026: 49 regresi dan 19 tes fokus lulus (cakupan tumpang
tindih); Chrome melalui app.py/launcher nyata lulus after.json dan safety.json.
Fingerprint produksi/protected cocok. Akun fixture dinonaktifkan, kredensial
sementara dihapus, server 8551 milik tugas dihentikan melalui marker.
Lihat docs/RELOGIN_FIX.md untuk sumber penyebab dan batasan deployment.
