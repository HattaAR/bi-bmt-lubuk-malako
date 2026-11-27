# Perbaikan waktu tampil terarah — 27 Oktober 2026

Kelanjutan `DISPLAY_DIAGNOSIS.md`, memakai probe pengguna pada 982×776 CSS px,
DPR 1,25. Implementasi tidak mengubah desain, rumus KPI, model, Excel, data
produksi, autentikasi, TLS atau animasi aplikasi.

## Penyebab yang dibuktikan

Probe pengguna menunjukkan Kualitas sudah mempunyai KPI terlihat sekitar
361 ms, tetapi status browser baru tidak berjalan pada 1702 ms. Itu bukan
bukti query berjalan selama 1702 ms. Versi motion `f70ab4e41e35` cocok dengan
file pengendali aplikasi yang diuji. Focus false pada saat menyalin Console,
cancelled dan komponen di bawah viewport tidak ditafsirkan sebagai kegagalan.

Instrumentasi tambahan hanya di proses tes memisahkan worker, callback akhir,
pembaruan pemantau modul dan pesan status. Satu kontrol mereplikasi polanya:

| Tahap Kualitas, satu navigasi kontrol | ms sejak klik |
|---|---:|
| Fetch SELECT terakhir | 140 |
| Worker/ScriptRunner kembali | 219 |
| KPI terlihat di browser | 339 |
| Klik kategori diakui | 524 |
| Dropdown native terbuka | 639 |
| Pesan status tidak berjalan dikirim server | 1193 |
| Browser melihat status tidak berjalan | 1242 |

Di antara worker kembali dan pengiriman status, `update_watched_modules()`
memakan **968 ms**. Kontrol lain mengukur 794–982 ms pada Kualitas pertama,
dan sekitar 0,2–0,4 ms pada ulang tanpa modul baru. Source Streamlit 1.66.1
memanggil pembaruan watcher sinkron dalam callback event-loop setelah
mengantrikan `script_finished`, sebelum mengantrikan perubahan status.
Akibatnya callback dapat menunda pengiriman status, bahkan delta UI yang
masih berada di antrean. Ini pekerjaan nyata, bukan indikator yang disembunyikan.

Pengukuran ini membuktikan mekanisme pada fixture yang sama; bukan trace
retrospektif proses pengguna pada epoch klik sebelumnya. Biaya persis 1341 ms
antara KPI dan status pada sesi pengguna belum terurai per fungsi di servernya.

Hambatan kedua tetap sesuai diagnosis: `st.dataframe()` pada expander Riwayat
tertutup menjalankan pekerjaan server cold sekitar 1,6 detik. Durasi itu
mencakup panggilan Python/Arrow/enqueue, bukan render browser atau SQL murni.

## Perubahan

1. `pages/executive/history_trends.py` menggunakan expander ber-key dengan
   `on_change='rerun'` dan `.open`. Penyusunan baris dan dataframe hanya terjadi
   ketika dibuka. Pembukaan menjalankan guard dan pembaca snapshot terbaru;
   tidak memakai hasil tertutup sebagai cache. Penutupan menghapus dataframe.
2. `scripts/run_dashboard.py` menyediakan mode runtime dengan flag resmi
   `--server.fileWatcherType none --server.runOnSave false`. Pemantau perubahan
   kode bukan bagian pembacaan publikasi atau otorisasi database. Guard tetap
   dibaca ulang; tidak ada cache koneksi/principal baru atau patch library.
3. Peluncur menetapkan direktori kerja ke root proyek sebelum memanggil CLI,
   termasuk jika dipanggil dari direktori lain. Dengan demikian konfigurasi
   proyek dan aset lokal tidak bergantung pada lokasi terminal. Tes ini
   gagal pada kedua mode sebelum penambahan `os.chdir(ROOT)` dan kini lulus.
4. Mode pengembangan tetap tersedia melalui `--dev`, dan perintah lama
   `streamlit run app.py` tidak berubah. `.streamlit/config.toml` dipertahankan.
   Mode runtime harus **di-restart setelah mengedit kode Python**; tidak
   menjanjikan hot reload. Proses pengguna pada 8501 tidak dihentikan/restart.
4. Probe diagnostik mencatat event akhir animasi secara terpisah. Timestamp
   `first_settled` atau status tidak berjalan sebelumnya dapat lebih lambat
   daripada akhir animasi, sehingga tidak dipakai sebagai durasi animasi.
   Script browser juga memuat parser protobuf sebelum pengukuran, agar import
   alat ukur tidak menunda percobaan klik nyata.

Tidak mengubah `assets/js/motion.js`, CSS, login, atau halaman Kualitas.
Durasi/aturan animasi angka dan grafik tetap sama. Tidak menyetel status
proses browser secara manual, menambah overlay atau menyimpan data lama.

## Sebelum/sesudah

Chrome 155, 982×776, DPR 1,25, scale 1, login native dan app.py asli, satu
fixture 427 kontrak yang sama. Seluruh query signature/urutan sama. Kondisi
animasi tetap aktif. Tidak ada suite tes yang bersamaan dengan sampel waktu;
sampel baseline terakhir selesai sebelum tes AppTest dimulai.

Data dalam ms sejak klik. Ulang Kualitas adalah median dua navigasi dari
Beranda pada tiap fase. Klik menu halaman yang sudah aktif dipisahkan karena
merupakan rerun tanpa perubahan dan memang tidak mengulang animasi.

| Kualitas | KPI terlihat | Grafik terlihat | Tabel terlihat | Status proses selesai | Animasi selesai |
|---|---:|---:|---:|---:|---:|
| Pertama sebelum | 1137 | 1199 | 1237 | 1158 | 1671 |
| Pertama sesudah | 387 | 484 | 540 | 427 | 941 |
| Ulang sebelum | 292 | 326 | 375 | 290 | 808 |
| Ulang sesudah | 264 | 316 | 364 | 250 | 798 |

Pada pasangan pertama, fetch data tetap **149 → 145 ms** dan worker kembali
**245 → 248 ms**. Pengurangan besar berada setelah pekerjaan data, sesuai
penghapusan biaya watcher pada mode runtime. Grafik/tabel diukur sesudah
scroll terkontrol berurutan, bukan semuanya terlihat pada layar awal.

| Kontrol tambahan | Sebelum | Sesudah | Batas interpretasi |
|---|---:|---:|---|
| Riwayat pertama: worker kembali | 1907 | 206 | Dataframe tertutup tidak lagi dibuat |
| Riwayat pertama: status proses selesai | 3090 | 291 | Watcher juga tidak aktif di runtime |
| Riwayat pertama: tabel utama terlihat | 252 | 311 | Awalnya sudah cepat; tidak membaik pada sampel ini |
| Beranda pertama yang diukur: KPI | 410 | 647 | Sudah pernah dibuka saat login; n=1, lebih lambat |
| Beranda ulang: KPI | 182 | 247 | n=1; tidak mengklaim semua halaman lebih cepat |

Warm Kualitas tidak membaik besar karena watcher sebelumnya memang hampir
tidak bekerja. Semua angka cold hanya satu sampel; variasi penjadwalan/cleanup
Windows masih ada. Baseline Riwayat memakai capture sebelum lazy rendering;
baseline Kualitas final menggunakan sumber Kualitas yang identik, dengan
parser diagnostik sudah dimuat sebelum pengukuran. Tidak mengulang audit
sembilan halaman/36 navigasi per kondisi.

### Pemeriksaan tambahan Beranda (kelanjutan)

Lonjakan 647 ms ditinjau dengan hanya tiga kunjungan Beranda per mode,
masing-masing sesudah Kualitas. Server/browser baru pada setiap mode,
982×776 CSS px DPR 1,25, animasi aktif, 427 fakta sintetis yang sama,
urutan dan query identik. Tidak menimpa konfigurasi fixture sebelumnya;
metadata baru berada di `home-check/fixture.json`.

| Beranda, median n=3 per mode | Development (auto) | Runtime (none) |
|---|---:|---:|
| Fetch SELECT terakhir | 114 | 132 |
| Worker kembali | 181 | 201 |
| KPI terlihat | 280 | 246 |
| Grafik setelah scroll terkontrol | 312 | 303 |
| Tabel setelah scroll terkontrol | 346 | 335 |
| Status proses selesai | 270 | 285 |
| Animasi selesai | 813 | 803 |

Rentang KPI development 257–282 ms; runtime 221–289 ms. Rentang tabel
333–353 dan 325–355 ms bertumpang tindih. Lonjakan 647 ms tidak terulang;
tidak ada perlambatan tampilan Beranda yang konsisten pada pemeriksaan ini.
Server runtime justru 18–20 ms lebih lama dan status selesai 15 ms lebih
lama. Hasil kecil ini bukan bukti semua sesi/halaman lebih cepat atau
jaminan regresi tidak mungkin terjadi. Penyebab spesifik satu sampel 647 ms
tidak dapat ditetapkan retrospektif; tidak dibuat perubahan kode Beranda.
Data mentah dan ringkasan: `docs/screenshots/render-fix/home-check/`.

## Interaksi dan pengujian

- Kontrol yang menyerupai probe pengguna berhasil memilih kategori pada
  524 ms dan membuka dropdown pada 639 ms **ketika status masih running**.
  Jadi status tersebut bukan batas mutlak interaktivitas halaman.
- Sesudah perbaikan: klik kategori nyata diakui sekitar **601 ms**, dropdown
  sekitar **801 ms**, sementara akhir animasi **941 ms**. Empat animasi masih
  aktif saat percobaan kategori. NPF tidak berubah oleh sorotan.
- `usable_ms` lama tetap proxy DOM/handler, bukan bukti semua kontrol bisa
  dipakai tepat pada milidetik itu. Bukti tambahan berupa mouse/keyboard CDP,
  perubahan aria hasil klik, dan pembandingan filter/reset terhadap layanan.
- Enam pemeriksaan browser lewat app.py lulus: marketing cocok dengan layanan,
  reset cocok pada publikasi sama, Riwayat tertutup tanpa dataframe, buka
  menampilkan dataframe nyata, tutup menghapusnya, serta pencabutan role tes
  mengembalikan login bersih pada mode runtime. Role sintetis dikembalikan.
- Tiga tes History terarah lulus: lazy open/close dengan publikasi baru,
  guard/direct-access/gangguan DB, dan snapshot sekali saat pointer berubah.
  Tes lazy dibuktikan gagal sebelum perubahan karena dataframe sudah dibuat.
- Empat tes peluncur lulus: runtime/dev flags, app.py asli, port invalid ditolak,
  serta cwd root pada kedua mode ketika terminal berada di direktori lain;
  tidak mengubah flag CORS/XSRF. Python compilation dan JS syntax diperiksa.
- AppTest dibedakan dari browser Chrome nyata. Tidak mengulang suite 61 tes.

Closed History tidak mempunyai panggilan dataframe pada sampel sesudah;
fungsi itu baru terukur satu kali ketika pemeriksaan browser sengaja membuka
expander. Render tabel yang diminta pengguna masih dapat mempunyai cold cost;
perbaikan ini meniadakan pekerjaan tersembunyi, bukan mempercepat Arrow itu sendiri.

## Menjalankan

Dari direktori proyek, pada peluncuran berikutnya:

```powershell
.venv\Scripts\python.exe scripts/run_dashboard.py
```

Jika ingin mencoba tanpa menghentikan server 8501 yang sedang dipakai:

```powershell
.venv\Scripts\python.exe scripts/run_dashboard.py --port 8502
```

Untuk mengedit kode dengan pemantauan perubahan:

```powershell
.venv\Scripts\python.exe scripts/run_dashboard.py --dev
```

Login dilakukan sendiri; tidak ada akun/password contoh. Mode runtime
mempertahankan konfigurasi keamanan dan koneksi existing.

Pemeriksaan sederhana di browser sendiri: buka `http://127.0.0.1:8502`
setelah peluncuran runtime, login, lalu buka Kualitas satu kali dan scroll
ke grafik/tabel. Coba dropdown sebelum animasi selesai. Bila ingin mencatat
waktu, gunakan `docs/diagnostics/browser_display_probe.js` yang sama dan
`window.BMTDisplayProbe.report()`; jangan menjadikan komponen di luar viewport
atau status running sebagai satu-satunya ukuran dapat digunakan.

Pada verifikasi akhir, port pengguna 8501 masih dapat dihubungi dan tidak
dihentikan. Server pengujian milik pemeriksaan ini sudah berhenti. Login
sintetis tambahan dinonaktifkan di database tes dan berkas kredensial
sementara dihapus; tidak mengubah akun produksi.

## Bukti dan keterbatasan

- `docs/screenshots/render-fix/comparison.json` dan `joined.json`: pasangan
  waktu yang dicocokkan, termasuk data/server/watcher dan animasi terpisah.
- `watcher-on-control/` serta log finish terkait: contoh KPI lebih dulu
  terlihat daripada status selesai, cocok dengan pola probe pengguna.
- `interactions/quality-982.png`, `history-closed-982.png`,
  `history-open-982.png`, `interactions.json`: bukti UI sintetis, bukan data BMT.
- `history-paint/history-dataframe-visible-982.png`: grid benar-benar berada
  dalam viewport setelah scroll, bukan hanya node dataframe yang dibuat.
- `integrity-final.json`: fingerprint produksi/Excel dan cleanup kredensial.

Tidak mengklaim proses live 8501 sudah mendapat mode runtime, semua cold-start
hilang atau Beranda lebih cepat. Untuk memeriksa sisa jeda pada sesi pengguna,
cukup satu probe Kualitas pertama setelah menjalankan mode runtime, dengan
scroll ke grafik/tabel. Gunakan helper terbaru agar akhir animasi terpisah
dari selesai proses. Jika jeda 1,7 detik tetap ada, itu perlu korelasi server
sesi tersebut; jangan menebak query/animasi sebagai penyebabnya.

Sebagian capture headless Riwayat setelah scroll masih tidak melukis elemen
statis sidebar dengan lengkap; capture Kualitas menampilkannya lengkap.
Ini keterbatasan capture yang telah dicatat pada diagnosis sebelumnya, bukan
bukti bahwa penyebab internalnya sudah pasti atau telah diperbaiki. Tidak
mengubah CSS sidebar untuk menyamarkan hasil tersebut.
