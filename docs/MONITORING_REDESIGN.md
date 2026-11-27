# Pemantauan & Prioritas — redesign 29 Oktober 2026

Lingkup hanya daftar Pemantauan dan dialog detail. Referensi desain UI:
Beranda terbaru, Kualitas terbaru, serta pasangan `screen.png`/`code.html` pada
`references/pimpinan/pemantauan_prioritas_bi_bmt_lubuk_malako/` dan
`references/pimpinan/detail_pembiayaan_bi_bmt_lubuk_malako/`.
Gambar/HTML lama memberi konteks informasi; gaya terbaru menggantikan visualnya.

## Informasi dan tindakan

Pemetaan keputusan mengikuti `HOME_REDESIGN.md` dan definisi PRD/KPI existing:

| Tujuan | Informasi/presentasi | Tindakan |
|---|---|---|
| Menemukan kontrak yang perlu diperiksa | Perlu Ditinjau / Semua Pembiayaan; pencarian kode anonim, marketing/sektor, kolektibilitas, kondisi tunggakan | Cari, filter, reset, urutkan |
| Memahami cakupan hasil | Satu baris jumlah kontrak, outstanding, tunggakan, menunggak dan KL/D/M | Ringkasan seluruh hasil filter; nilai penuh melalui tooltip |
| Memilih record | Tabel delapan kolom, nominal penuh rata kanan, badge kategori, alasan tercatat | Pagination; detail |
| Memeriksa kondisi kontrak | Kode anonim, nominal awal/saldo/tunggakan, marketing/sektor, tanggal valid dan kode sumber | Kembali tanpa kehilangan state; Simulasikan Pokok |

Tidak ada grafik tambahan, deretan kartu KPI, penilaian tinggi/rendah,
skor prediksi, penugasan atau riwayat tindak lanjut buatan. Menunggak dan
KL/D/M dapat beririsan; hitungan tidak dijumlahkan sebagai kontrak unik.

## Implementasi dan batas data

- `pages/executive/monitoring.py` mempertahankan URL, guard dan satu tindakan
  `read_monitoring` terproteksi. Seluruh konteks, ringkasan, baris dan detail
  memakai pembacaan publikasi tunggal READ ONLY / REPEATABLE READ existing.
  Tidak mengubah database/service/ETL atau rumus bisnis.
- Toolbar native mempertahankan key widget/session, opsi dan callback.
  Urutan, kondisi tunggakan dan ukuran halaman dipulihkan ke default valid
  bila widget dikosongkan. Dimensi/kolektibilitas tetap boleh None = semua.
  Perubahan filter/sort/ukuran tetap mereset nomor halaman.
- Ringkasan memakai `result['summary']`, bukan penjumlahan `rows` halaman.
  Nominal ringkasan disingkat dengan tooltip tepat; tabel menampilkan rupiah
  lengkap. Delapan kolom tetap ada. Kode dan aksi detail melekat pada kedua
  tepi wadah saat scroll horizontal; tidak menyembunyikan kolom tengah.
- Tanggal kosong/anomali tetap —, berada setelah tanggal valid pada kedua
  arah sort. Detail memberi catatan anomali tanpa menebak tahun atau
  menghapus nominal kontrak. Tanggal posisi unknown tetap di header/detail;
  tidak menghitung hari terlambat atau indikator waktu.
- Dialog native tetap berada di pusat layar, dapat digulir pada laptop
  sempit/pendek. Back, X dan Escape tidak mereset pencarian/filter/sort/page.
  Detail lama ditolak setelah publikasi berganti. Simulasi menerima kode
  anonim dan ID publikasi yang sama melalui fungsi existing.
- CCv2 tabel tidak mengganti DOM bila HTML identik. Browser membuktikan
  node tabel dan input/urutan/page tetap sama setelah dialog ditutup.
  HTML berbeda diganti atomik; tidak menahan baris lama di bawah filter baru.
  Penyimpanan string HTML hanya pada node komponen sesi browser tersebut,
  bukan cache global/koneksi/identitas. Semua teks sumber tetap di-escape.

## Gaya dan animasi

Marker `monitor_redesign` mengaktifkan shell abu-abu/putih/teal, Inter lokal,
sidebar 224 px dan header bersama. Aturan header Kualitas dipindahkan ke
stylesheet shell tanpa mengubah nilainya. CSS Pemantauan lama diganti dan
dikonsolidasikan, tidak ditumpuk dengan override tambahan.

Controller `motion.js` yang sama mendapat opt-in `monitor`: tabel masuk
sekali per kunjungan (180 ms), dialog 220 ms. Tidak ada counter angka atau
animasi berantai per baris. Filter/pagination dan rerun biasa tidak memulai
ulang entry. Dialog merupakan portal di luar stMain sehingga didaftarkan
secara eksplisit ke API controller, tanpa observer/runtime tambahan.
Reduced-motion langsung menampilkan final. Perubahan cepat memakai data
terakhir; tidak memakai sleep, delay query atau overlay loading baru.
Dismissal tetap mengikuti lifecycle dialog native; CSS exit ringan hanya
berlaku ketika native overlay mempertahankan fase data-exiting.

## Pemeriksaan dan bukti

Seluruh penulisan memakai database `bi_bmt_test_*`, akun dan tanggal sintetis.
Browser menjalankan **app.py asli**, login Argon2id normal pada port 8540.
Fixture/harness dipelihara di `scripts/monitoring_redesign_fixture.py` dan
`scripts/check_monitoring_redesign.py`. Tidak ada bypass dalam aplikasi utama.

Artefak: `docs/screenshots/monitoring-redesign/`.

- `tests.log`: 20 tes terarah lulus: 9 integrasi Pemantauan, 3 presentasi baru,
  serta regresi formatter/scope/controller Beranda. Tidak mengulang suite proyek.
- `controls-final.log`: 2 pemeriksaan terdampak pengelolaan clear/default widget
  lulus. Salah satunya pengulangan tes UI sebelumnya, bukan tambahan tes unik.
- `ordering-progress.json`: pencarian, filter gabungan/reset, kedua cakupan,
  sort nominal dan tanggal. Kedua arah mencakup 23 baris melalui 3 halaman,
  15 tanggal valid dan 8 kosong/anomali terakhir, tanpa duplikasi/lompatan.
- `browser-final.json`: state detail/pagination tetap, Simulasi, zero/empty
  melalui cakupan/pencarian, reduced-motion, font, kontras, versi detail lama,
  logout/login dan admin tidak memiliki akses pimpinan. Tampilan 1366×768,
  1440×900 DPR 1 dan 982×776 DPR 1,25: overflow halaman 0, seluruh kolom tetap
  ada; sidebar/logo/menu dan tombol buka/tutup diperiksa.
- Font nyata Chrome: Inter lokal. 133 sampel teks/nominal/badge/kontrol lulus
  dengan minimum 4,57:1. Glyph info/dropdown tetap Material Symbols.
- `detail-motion.json` dan `detail-motion-*.png`: frame nyata opacity 0,86→1,
  pergeseran 6→0 px, event detail start/end saja. Ini sampel frame, bukan video
  real-time atau 60 fps. Tidak menyatakan peningkatan performa terukur.
- `controls-browser-final.json`: perubahan cepat marketing, pilihan sort/
  ukuran, reset dan screenshot terakhir sesudah perapian state kontrol.
- `list-{1366,1440,982}.png`, `list-bottom-*.png`, `list-full-*.png`,
  `detail-*.png` dan `detail-bottom-*.png`: screenshot sintetis. Full-page
  memperpanjang tinggi viewport setelah pemeriksaan ukuran asli, dengan lebar
  dan DPR tetap. DPR 1,25 menghasilkan lebih banyak piksel daripada CSS px.

Pengujian dropdown menemukan event scroll yang menutup popover bila skrip
membuka dropdown pada task yang sama. Harness kini menunggu scroll selesai
lalu mengirim klik pointer native. Ini perbaikan harness, bukan alasan untuk
mengubah aplikasi. Probe font juga dipersempit ke span glyph, bukan induknya.
Hasil fungsi yang telah lulus dipakai kembali saat pemeriksaan dilanjutkan.

Batas: tanggal posisi belum terkonfirmasi; tidak ada skor/tindak lanjut/
penugasan yang diintegrasikan. Pada 982 px tabel perlu scroll horizontal di
dalam wadah, dialog panjang perlu scroll vertikal. Belum merupakan UAT sesi
pengguna atau pemeriksaan ponsel. Login, layanan data dan halaman lain tetap
dipertahankan; perbandingan geometri/style Beranda dan Kualitas lulus.

Jalankan `.\dev` dari root, masuk executive, buka Pemantauan & Prioritas.
Mode runtime memerlukan restart milik pengguna untuk memuat perubahan kode.
Server pengguna tidak dihentikan. Fingerprint/cleanup akhir dicatat pada
`integrity-after.json` dan `completion.json`; tidak ada commit/push.

Verifikasi akhir: seluruh boolean fingerprint/cleanup bernilai true. Isi bi_bmt,
Excel raw, dev.cmd, autentikasi, database/service/ETL dan berkas terlindungi tetap
identik baseline. Kontrak sumber hanya menemukan perubahan Python pada
`pages/executive/monitoring.py` dan `src/ui/executive/monitoring.py`; geometri,
font dan warna Beranda/Kualitas sama dengan baseline browser. Akun sesi
browser sintetis nonaktif, rahasia sementara dihapus, port uji 8540 tertutup.
Kompilasi dan `git diff --check` lulus. Halaman siap untuk tinjauan pengguna;
redesign tidak diteruskan ke halaman lain.
