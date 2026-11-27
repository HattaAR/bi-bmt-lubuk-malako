# Redesign Simulasi Jadwal

Lingkup: presentasi Simulasi, tanpa perubahan layanan/aturan/snapshot/guard.
Gunakan shell modern dan satu step chart dari jadwal hasil layanan; saldo
awal diberi label sebelum pembayaran pertama, bukan hari/tanggal posisi baru.

- [x] Baca aturan, kode, dokumentasi, referensi gambar/HTML dan pemetaan keputusan.
- [x] Baseline integritas/visual dengan fixture, akun dan port terpisah.
- [x] Tes chart extraction/step, nol, invalid, pembulatan dan jadwal layanan.
- [x] Shell/form ringkas, hasil/alternatif/jadwal, chart dan animasi scoped.
- [x] App.py asli: Pemantauan/detail, hitung/reset/input, stale result/snapshot/akses.
- [x] Tiga viewport: keyboard, kontras, sidebar, overflow, motion/reduced-motion.
- [x] Screenshot/rekaman, regresi terdampak, dokumentasi, integritas dan cleanup.

Hasil: docs/SIMULATION_REDESIGN.md. 18 tes unik lulus; empat tes UI/grafik
diulang setelah CCv2 berubah. Regresi konteks kembali ditambahkan setelah
browser menemukan widget pencarian dibersihkan ketika pindah halaman.
Full callback/navigasi lulus di browser; keterbatasan registry dialog AppTest
dicatat. GIF 13 frame tersampel 2,762 detik terdekode di Chrome, bukan video
60 fps. Fingerprint produksi/protected baseline lulus, secret dihapus,
akun sintetis dinonaktifkan, port 8544 ditutup. Berhenti untuk tinjauan Simulasi.
