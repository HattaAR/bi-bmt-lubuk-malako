# Penyelarasan animasi empat halaman

Spesifikasi pengguna 16 November 2026 sudah mengotorisasi pemeriksaan dan
implementasi terbatas pada Ringkasan, Pemantauan/detail/simulasi, Jatuh Tempo,
dan Konsentrasi. Tidak membuat desain, controller, observer atau library baru.

Pola yang dipakai: controller CCv2 yang ada, satu MutationObserver stMain,
registrasi eksplisit portal dialog, IntersectionObserver dan RAF/WAAPI existing.
Nilai final/server dan kontrol langsung tersedia; JS gagal tidak menyembunyikan
konten. Reduced-motion final langsung. Tabel tidak dibuat cascade.

- [x] Baseline berkas/data/staging; amati browser sebelum perubahan.
- [x] Tes presentasi penanda dan identitas animasi terlebih dahulu.
- [x] Opt-in empat halaman: entry panel/kartu, bar horizontal, hasil simulasi.
- [x] Controller membedakan entry/data, identitas kelompok, zero/reset, dialog;
  hanya komponen berubah berulang, tanpa replay hover/rerun biasa.
- [x] Browser asli + launcher/middleware, DB sintetis: empat halaman, tiga
  viewport, RAF/WAAPI, scroll/navigasi/filter/tab/reset/pagination/detail/skenario.
- [x] Reduced-motion/JS gagal, guard/logout serta dampak controller pada halaman
  lain; tes regresi relevan saja.
- [x] Dokumentasi/bukti gerak, integritas awal, cleanup milik tugas, berhenti.

Pembukaan detail memakai fade existing; penutupan tetap native tanpa delay.
Angka tabel/jadwal tidak dianimasikan. KPI Ringkasan mempertahankan counter;
tidak memaksa semua angka baru menghitung. Animasi bukan pengukur loading.

Verifikasi browser penutup: `final/browser.json`, `final/review.json`, dan
`final/data-review.json`. Regresi kosong/reset terbukti RED (hanya dua dari
empat batang kembali bergerak), lalu GREEN (empat); penanda absensi memakai
cache/observer existing. Script st.html dialog diganti signal CCv2 tanpa
controller baru; satu hasil per skenario, nol replay Hitung input sama.
Scroll/popup harness dan selector tombol diperbaiki tanpa mengubah UI bisnis.
17 tes Python unik (16 sebelumnya + satu kasus baru); eksekusi ulang sembilan
tes pure dan satu AppTest dialog tidak dihitung sebagai tes unik tambahan.
Satu tes Node signal, syntax/compile lulus. Lihat `docs/PAGE_MOTION.md` untuk
batas bukti, GIF tersampel, per halaman dan cara meninjau. Cleanup/integritas
ditutup hanya setelah `integrity-after.json` tersedia dan port milik fixture
terbukti berhenti. Tidak menjanjikan hilangnya jeda rerun native Streamlit.

Penutupan aktual: `integrity-after.json` cocok dengan baseline awal produksi,
77 berkas terlindungi, dan staging. Tiga akun browser dinonaktifkan/hash password
dikosongkan; kredensial privat dihapus. Akun pada empat DB unit milik tugas juga
terbukti sudah retired. Semua DB/bukti dan akun demo lain dipertahankan. Pemilik
port 37035 dicocokkan ke `scripts/stage_motion_fixture.py serve`, kemudian
dihentikan melalui stop-file; port tidak lagi listen. Server pengguna tidak
disentuh. Tidak commit/push atau mengubah staging.
