# Animasi Beranda — 29 Oktober 2026

Penyempurnaan perilaku **Beranda saja**, setelah pilot redesign. Layout, warna,
CSS, URL, key, snapshot, query, guard, dan rumus KPI tetap. Tidak ada dependensi
atau observer/controller baru. Ritme pada dokumen ini menggantikan durasi
450 ms pilot Beranda; halaman pimpinan lain tetap memakai perilaku legacy.

## Reproduksi sebelum perubahan

Video `animasi.mp4` dibaca ulang melalui decoder Chrome lokal: 19,533 detik,
768×576; lima frame di `docs/screenshots/home-motion/reference-video/`.
Gerak dan pergantian metrik dipakai sebagai acuan, tanpa meniru kamera/zoom.

Login normal pada `app.py` asli, port 8537, database sintetis terpisah.
Fixture berisi lima kontrak, termasuk satu outstanding nol, serta irisan
filter kosong. Tidak membaca data produksi untuk isi halaman pengujian.

Probe khusus pengujian mengamati identitas DOM, scope, nilai visual, event
motion dan pemanggilan Web Animations. Temuan dalam `before/browser.json`:

- DOM plot memang diganti pada rerun filter/metrik; satu instance runtime
  bertahan. Tidak ditemukan controller ganda pada reproduksi ini.
- Seluruh efek memakai 450 ms tanpa stagger; angka dan batang mulai hampir
  bersamaan. Filter/reset memulai ulang empat kartu dan panel pendukung juga.
- Pergantian metrik hanya menjalankan empat batang. Angka utama grafik
  sebelumnya bukan counter sehingga langsung diganti, berbeda dengan angka KPI.
- Pergantian metrik dengan proporsi batang sama **sudah** menghasilkan token
  baru dan empat animasi. Itu dipertahankan, bukan dilaporkan sebagai bug dedup
  yang tidak terbukti. Tidak mengubah lifecycle berdasarkan dugaan DOM reuse.

## Perubahan yang diterapkan

- `src/ui/executive/home.py`: atribut konteks data tanpa metrik, serta counter
  angka utama dengan satuan metrik baru. Kontrak tidak diinterpolasi menjadi
  rupiah; label/satuan baru datang bersama HTML hasil snapshot, lalu nilai
  visual bergerak dari nol menuju target baru. Teks aksesibel selalu final.
- `assets/js/motion.js`: klasifikasi entry/data/metric dari page visit, konteks,
  dan token. Entry memunculkan panel/kartu; filter/reset hanya menggerakkan data
  yang relevan. Counter yang nilainya tetap tidak diulang pada filter; perubahan
  metrik tetap me-reveal batang walaupun proporsinya sama.
- Panel **300 ms**, angka/grafik **760 ms**; easing existing dan stagger
  **60–180 ms** yang saling tumpang tindih. Bukan penundaan berantai per panel.
  Tidak ada sleep/query delay. Kontrol tetap mounted/enabled dan diuji saat
  animasi aktif. Fade mulai dari opacity 0,86; reveal grafik menyisakan bagian
  kecil terlihat agar tidak mengedipkan panel menjadi kosong.
- Pembatalan memakai runtime existing. Pekerjaan lama tidak boleh menulis nilai
  final ke root home dengan token baru. Pending/RAF/WAAPI tetap dibersihkan;
  tidak membuat observer, event loop, atau runtime kedua.
- Nilai nol tidak diberi counter yang berpura-pura berubah; hasil kosong tanpa
  batang/reveal data palsu. NPF unavailable tetap `—`. Reduced-motion langsung
  memakai hasil final.
- Angka utama memakai elemen `data` agar mewarisi tipografi total 25 px/32 px,
  bukan rule `span` untuk label 10 px. Ini memperbaiki regresi yang tertangkap
  saat inspeksi frame; seluruh stylesheet tetap identik dengan baseline.

Rerun Streamlit masih dapat mengganti DOM/menandai hasil sebelumnya stale
selama pembacaan. Controller tidak menyimpan overlay data lama atau mengganti
label lama menjadi label filter baru. Rerun biasa tidak memulai ulang efek;
tidak diklaim sebagai transisi SPA tanpa proses rerun.

## Pemeriksaan

- **12 tes terarah**: markup/format/context, motion, filter kombinasi/reset,
  kosong/nol/unknown, metrik dengan KPI tetap, dan pencabutan role. Seluruh
  penulisan pada database pengujian; log `targeted-tests-final.log`.
- Browser asli pada **1366×768**, **1440×900**, **982×776 DPR 1,25**: login dan
  kembali ke Beranda, marketing/sektor/kombinasi/reset, metrik berulang serta
  proporsi sama. Kasus metrik pada viewport sempit diuji saat kontrol terlihat,
  bukan menganggap pending efek di luar viewport sebagai kegagalan.
- Klik metrik cepat ketika efek masih aktif menghasilkan pilihan terakhir;
  filter cepat berakhir pada marketing kedua yang diminta. Nilai akhir cocok
  dengan fixture/layanan. Seluruh sampel menjaga kecocokan label dan satuan.
- Menu search/ordinary rerun tidak mengulang data. Pemeriksaan khusus segera
  setelah entry juga lulus (`entry-rerun-before-fix/entry-rerun.json`); nama
  folder adalah tahap pemeriksaan hipotesis, **tidak ada fix tambahan** karena
  hipotesis pengulangan panel tidak terbukti pada kasus itu.
- Kosong/nol, reduced-motion, nilai akhir, overflow, logo/sidebar, dan satu
  instance controller per trace lulus. Counter utama tetap 25 px dengan tinggi
  32 px pada ketiga viewport setelah koreksi markup.
- Regresi browser legacy: Kualitas, Konsentrasi, dan Marketing tetap beranimasi
  dengan nilai final benar. Tidak merombak desain/layanan halaman tersebut.
  Grafik historis belum tersedia pada fixture ini; tidak diklaim diuji visual.

Bukti: `after/browser.json`, `final-visible/visible-metrics.json`,
`entry-rerun-before-fix/entry-rerun.json`, `final/browser.json`, serta
`timing-summary.json`. Probe hanya diinjeksi pada Chrome pengujian; tidak
dimuat oleh aplikasi. Skrip yang dipelihara berada di `scripts/`.

## Waktu konten vs efek

Waktu dalam ms sejak aksi, **bukan durasi query**. Konten siap di sini berarti
root hasil baru sudah ada, tidak stale, dan script tidak lagi running. Aksi
kontrol saat animasi aktif diuji terpisah. Tidak mengklaim aplikasi lebih cepat.

| Aksi | Konten siap sebelum → final | Efek selesai sebelum → final |
|---|---:|---:|
| Login → Beranda | 912 → 918 | 1383 → 1883 |
| Kembali ke Beranda | 326 → 292 | 781 → 1211 |
| Filter marketing | 376 → 325 | 830 → 1273 |
| Kombinasi sektor | 354 → 299 | 807 → 1255 |
| Jumlah Kontrak, proporsi sama | 231 → 214 | 685 → 1167 |
| Outstanding, proporsi sama | 342 → 433 | 782 → 1376 |
| Reset | 293 → 368 | 748 → 1322 |

Observasi fixture yang sama, bukan median benchmark atau bukti perbaikan
performa menyeluruh. Capture memakai Chrome headless; run final juga bersamaan
dengan pemeriksaan tipografi di profil pengujian terpisah sehingga beban tidak
sepenuhnya identik. Waktu login mencakup autentikasi; jangan dianggap waktu SQL.
Efek sengaja selesai lebih lambat sesuai ritme yang diminta, sementara data
dan kontrol tidak menunggu efek. Animasi bawah layar dapat dimulai ketika
pertama terlihat; tabel di atas mengacu efek yang teramati pada trace.

## Rekaman dan batas bukti

- [Sebelum](screenshots/home-motion/before/home-motion.gif).
- [Final: masuk Beranda → filter/kombinasi → ganti metrik → reset](screenshots/home-motion/final/home-motion.gif).
- [Screenshot final 1440](screenshots/home-motion/final-visible/home-visible-1440.png).

GIF final 1440×900 sekitar **10,76 detik**, 47 frame hasil capture yang berbeda.
Interval pemutaran mengikuti timestamp capture asli, tanpa mempercepat alur.
Ini **GIF tersampel, bukan video real-time/60 fps**; sampling tidak menangkap
semua frame easing browser. Chrome berhasil mendekode dan menampilkan frame
yang berbeda (`final/gif-browser.json`). Frame awal mulai ketika Beranda sudah
terbuka setelah autentikasi; password/username login tidak direkam. Trace login
terpisah menangkap masuk pertama tanpa menyimpan kredensial pada bukti.

CSS/login/dev.cmd, halaman lain, database/ETL/model dan Excel raw dilindungi
fingerprint baseline. Setelah verifikasi, hanya server port 8537 dan kredensial
fixture tugas ini yang dibersihkan; tidak menghentikan server pengguna.
Hasil integrity/cleanup dicatat di `integrity-after.json` dan `completion.json`.
Tidak ada commit/push atau dependensi baru.

Untuk melihat hasil, restart proses runtime milik sendiri jika masih memakai
kode lama, lalu jalankan `.\dev` dari root proyek. Berhenti pada Beranda untuk
tinjauan pengguna; tidak menerapkan ritme baru ke halaman lain.
