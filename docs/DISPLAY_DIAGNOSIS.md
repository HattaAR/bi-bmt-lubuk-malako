# Diagnosis waktu tampil pimpinan — 27 Oktober 2026

Tahap diagnosis saja. Tidak mengubah `app.py`, `src`, halaman, CSS/JS aplikasi,
rumus, autentikasi, TLS atau teknologi. Pengukuran lama pada `PAGE_MOTION.md`
dipakai sebagai konteks, bukan diulang sebagai baseline.

## Lingkungan dan batas pemeriksaan proses

Pada awal pemeriksaan, port 8501 dilayani PID 16816, anak PID 26904.
Perintah keduanya adalah `.venv\Scripts\python.exe -m streamlit run app.py`;
peluncur menunjuk `.venv` workspace ini. Proses anak memakai executable
`D:\anaconda3\python.exe`, sesuai `home`/`executable` pada `pyvenv.cfg`.
Itu sendiri bukan bukti bahwa virtual environment salah.

Pembacaan langsung direktori kerja proses ditolak OS. Pada pemeriksaan HTTP
berikutnya, kedua PID tidak ditemukan lagi dan koneksi 8501 ditolak, termasuk
pemeriksaan tanpa proxy di luar sandbox. Tidak ada perintah penghentian yang
menargetkan PID/port 8501; sebab proses berakhir tidak dapat ditentukan.
Hanya server pengujian milik diagnosis pada port 8522 yang ditargetkan stop.
Karena itu **belum dapat memastikan versi modul dalam sesi Chrome pengguna**
atau mereproduksi waktu sesi tersebut. Probe anonim tidak mengirim login.

Untuk memastikan bundle sesi pengguna, probe browser di bawah melaporkan
`runtime_version`; bandingkan dengan SHA-256 12 karakter pertama
`assets/js/motion.js`. Hash aplikasi juga dicatat dalam artefak diagnosis.
Jangan menganggap kode di disk membuktikan bundle tab lama sudah diperbarui.

## Metode

- Streamlit 1.66.1, Chrome 155, **982×776 CSS px, DPR 1,25, scale 1**.
- `app.py` asli; login native melalui satu akun sintetis dan database tes baru
  berisi 427 kontrak. Fixture dibuat sekali sebelum perbandingan dan tidak
  diubah antar-kondisi. Metadata fixture interaksi lama tidak ditimpa.
- Animasi aktif versus `prefers-reduced-motion: reduce`. Kondisi nonaktif
  mematikan gerak, **tetap memuat CCv2 dan observer**, sehingga ini bukan
  pengukuran penghapusan seluruh runtime CCv2.
- Server/browser baru untuk masing-masing kondisi; sembilan halaman,
  satu kunjungan pertama dan tiga kunjungan ulang: **72 sampel**. Home sudah
  dibuka oleh login, sehingga kunjungan pertama yang diukur bukan cold Home.
- Sepuluh navigasi tambahan terarah memeriksa penerimaan pesan, dataframe,
  dan tabel Riwayat yang belum tercakup selector utama. Tidak mengulang suite
  fungsi atau regresi lama.
- Wrapper test-only mencatat waktu koneksi, execute/fetch, enqueue dan
  dataframe, tanpa SQL/parameter/data/password/hash password. Baca data selesai
  adalah akhir fetch SELECT terakhir dalam run, termasuk pemeriksaan akses.
- Browser mencatat dua frame terlihat, handler, font, observer, long task dan
  akhir animasi. Pengukuran grafik/tabel melakukan scroll otomatis berurutan;
  waktunya mencakup scroll, bukan klaim semuanya terlihat pada layar awal.
- `controls_ready` adalah handler tersedia. `content_usable` mengambil waktu
  terlama dari kontrol siap dan KPI/grafik/tabel terukur yang sudah terlihat.
  `settled` adalah run tidak lagi berjalan dan animasi aktif selesai; jika
  tidak ada animasi, **settled tidak diberi label akhir animasi**.
- Query signature/urutannya sama pada seluruh halaman antar-kondisi.
  Setiap sampel mempunyai satu run dan dua koneksi fisik. Tidak ada reload
  dokumen penuh pada navigasi. Instrumentasi baru lebih ringan dari profiler
  lama, sehingga angka baru tidak boleh dipromosikan sebagai percepatan kode.

## Waktu tiap tahap

Semua angka dalam ms sejak klik. Kunjungan pertama hanya satu sampel;
angka ulang adalah median tiga sampel. `—` berarti komponen tidak tersedia
pada tampilan itu, bukan nol.

| Kualitas Portofolio | Kerangka | Header | Data terbaca | KPI terlihat | Grafik terlihat | Tabel terlihat / konten siap | Animasi selesai |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pertama, aktif | 79 | 196 | 103 | 1044 | 1134 | 1175 | 1592 |
| Ulang, aktif | 85 | 176 | 123 | 295 | 339 | 389 | 824 |
| Pertama, nonaktif | 113 | 186 | 129 | 1122 | 1175 | 1225 | — |
| Ulang, nonaktif | 75 | 136 | 97 | 261 | 311 | 361 | — |

| Halaman | Konten siap pertama aktif | Ulang aktif | Ulang nonaktif | Animasi selesai ulang aktif |
|---|---:|---:|---:|---:|
| Beranda¹ | 593 | 322 | 336 | 789 |
| Kualitas | 1175 | 389 | 361 | 824 |
| Konsentrasi | 1255 | 371 | 323 | 803 |
| Marketing | 1269 | 336 | 338 | 769 |
| Pemantauan | 1215 | 324 | 330 | — |
| Historis² | 972 | 169 | 205 | — |
| Simulasi³ | 1064 | 223 | 230 | — |
| Riwayat & Tren⁴ | Panel awal 204 | Panel awal 319 | Panel awal 253 | — |
| Model & Metodologi⁵ | 1836 | 241 | 249 | — |

1. Home sudah dirender saat login.
2. Fixture tidak memiliki publikasi historis; yang diukur adalah keadaan belum
   tersedia. Tidak memakai aktif sebagai pengganti atau mengarang grafik.
3. Halaman pemilihan kontrak, belum memilih/menghitung skenario.
4. Sampel utama menargetkan panel kosong, bukan tabel laporan. Suplemen dengan
   browser baru/server hangat mengukur tabel utama terlihat **380 ms**, kontrol
   siap 363 ms, tanpa animasi. Ini bukan sampel cold-server yang sebanding.
   Pada kunjungan cold utama, run baru benar-benar settled sekitar **3118 ms
   aktif / 3168 ms nonaktif** walaupun panel awal sudah dapat digunakan.
5. Tab Penggunaan Skor; bukan tabel metrik yang belum terverifikasi. Ini konten
   utama paling lambat pada urutan kunjungan pertama yang diukur. Urutan dapat
   dipengaruhi pekerjaan halaman sebelumnya; bukan peringkat universal.

Nilai lengkap per tahap/per halaman tersedia di
`screenshots/display-diagnosis/summary.json` dan `joined-samples.json`.

Waktu server berikut memakai sampel aktif yang sama, bukan eksperimen baru.
Setiap sel adalah **pertama → median ulang**, dalam ms sejak klik:

| Halaman | Fetch terakhir selesai | ScriptRunner kembali |
|---|---:|---:|
| Beranda (sudah dibuka saat login) | 262 → 104 | 378 → 191 |
| Kualitas | 103 → 123 | 185 → 227 |
| Konsentrasi | 149 → 122 | 223 → 199 |
| Marketing | 176 → 100 | 244 → 173 |
| Pemantauan | 154 → 118 | 225 → 205 |
| Historis belum tersedia | 108 → 81 | 154 → 146 |
| Simulasi, pemilihan kontrak | 144 → 111 | 208 → 181 |
| Riwayat & Tren | 105 → 108 | 1921 → 188 |
| Model & Metodologi | 288 → 109 | 452 → 187 |

Fetch terakhir sejak klik mencakup waktu awal run, koneksi dan guard sebelum
pembacaan; bukan durasi SQL murni. ScriptRunner kembali mencakup bagian
cleanup server dan tidak membuktikan browser sudah melukis hasil.
**Model** paling lambat menampilkan konten utama pada urutan pertama ini
(1836 ms); **Riwayat** paling lama menjadi settled (3118 ms). Itu dua ukuran
berbeda. Pada Historis/Simulasi/Model, angka kesiapan primer adalah kesiapan
DOM/kontrol sasaran, bukan uji tindakan lanjutan atau seluruh tab halaman.

## Terbukti dan belum terbukti

**Terbukti:**

- Mematikan gerak tidak menghilangkan jeda awal sekitar satu detik. Pada
  empat halaman bergrafik, selisih median KPI pertama terlihat saat ulang
  hanya sekitar −9 sampai +40 ms; sampel kecil tidak mendukung klaim bahwa
  selisih kecil tersebut seluruhnya disebabkan animasi.
- Animasi tetap menunda **nilai/proporsi final** sekitar 0,43–0,48 detik
  dibanding konten siap nonaktif. Kontrol tidak menunggu animasi.
- Observer animasi memakan sekitar 4–8 ms kumulatif pada kunjungan ulang
  halaman grafik; pengamatan awal sekitar 31–99 ms. Ada biaya browser nyata,
  tetapi itu tidak menjelaskan seluruh jeda awal 0,8–1,5 detik.
- Tidak ada antrean Promise yang menunggu animasi untuk merender halaman lain.
  Fade kartu dimulai pada opacity 0,85; runtime tidak menyetel seluruh halaman
  ke opacity nol/hidden. Reveal memang menyembunyikan sebagian batang sampai
  terungkap; angka counter belum final selama gerak.
- Seluruh 72 sampel: satu run per klik, dua koneksi fisik, empat SELECT akses,
  5–12 SELECT total menurut halaman. Query roundtrip hangat sekitar 6–25 ms
  pada kondisi aktif, koneksi sekitar 22–49 ms; data lengkap sekitar 81–123 ms.
  Itu pengukuran klien DB, bukan waktu CPU MySQL terisolasi atau produksi.
- Cache aset publik hangat mempunyai **nol cache miss**. Tidak ditemukan
  alasan menghapus pemeriksaan role, mengubah TLS atau menambah cache koneksi.
- `pages/executive/history_trends.py` selalu menjalankan `st.dataframe()`
  dalam expander riwayat walaupun tertutup. Wrapper terarah mengukur **1645 ms**
  pada pemakaian pertama; query sudah selesai sebelumnya. Enqueue dataframe
  baru terjadi sekitar 1787 ms sejak klik. Ini pekerjaan backend tersembunyi
  yang nyata, bukan animasi atau query lambat.
- Pada satu pengukuran Model, enqueue terakhir sekitar 176 ms dan script
  selesai 246 ms, tetapi pesan header baru teramati browser sekitar 1438 ms
  dan terlihat sekitar 1498 ms. Sebagian jeda berada di antara enqueue dan
  pemrosesan pesan/paint, bukan di query.

### Tepatnya apa yang diukur 1,64 detik

`tracked_dataframe()` pada launcher diagnostik mengambil wall-clock tepat
sebelum memanggil `original_dataframe(*args, **kwargs)` dan sesudah fungsi
kembali. Pada sampel terarah yang sama:

| Batas waktu Riwayat | ms sejak klik |
|---|---:|
| Fetch SELECT terakhir selesai | 126,5 |
| Masuk panggilan `st.dataframe` | 142,3 |
| Panggilan kembali; durasi 1644,6 ms | 1786,9 |
| ScriptRunner kembali | 1849,1 |
| Browser settled, tanpa animasi | 2961,0 |

Ini **durasi panggilan server**, bukan durasi render browser dan bukan waktu
CPU murni. Implementasi versi terpasang melakukan lazy import `pyarrow`,
validasi/konversi data, marshaling Arrow/protobuf dan enqueue sebelum kembali.
Pengukuran belum memisahkan biaya import, konversi/serialisasi, enqueue dan
penjadwalan thread; jangan menyebut seluruh 1644,6 ms sebagai serialisasi saja.
Pembuatan argumen `event_rows(...)` terjadi sebelum masuk wrapper dan tidak
termasuk durasi ini. Browser dapat menampilkan panel awal sementara panggilan
server tersebut masih berjalan. Selisih sampai browser settled juga tidak
boleh ditambahkan ke biaya dataframe atau dianggap animasi.

Sampel ini hanya membuktikan pekerjaan tersembunyi di **Riwayat & Tren**.
Tidak membuktikan penyebab seluruh halaman atau semua kelambatan sesi pengguna.
Nilai 3118/3168 ms pada tabel di atas berasal dari sampel utama lain; jangan
digabung menjadi satu timeline dengan sampel terarah 2961 ms ini.

**Belum terbukti:**

- Belum memisahkan seluruh antrean server, pengiriman socket, penjadwalan
  browser dan bootstrap komponen. Timestamp penerimaan CDP bukan packet
  capture di jaringan. Tidak menetapkan MySQL, Streamlit, jaringan atau CCv2
  sebagai penyebab tunggal. Hook ASGI tambahan tidak menghasilkan artefak
  tersimpan saat proses tes dihentikan; tidak digunakan sebagai bukti.
- Biaya bootstrap CCv2 terpisah belum diisolasi dengan menghapus komponen;
  itu sengaja tidak dilakukan agar jalur aplikasi/layout tetap sama.
- Data fixture dan tiga pengulangan tidak membuktikan latensi pada browser,
  akun, cache, beban komputer atau proses produksi pengguna.

## Perbaikan terkecil yang disarankan — belum diterapkan

1. **Tunda dataframe expander riwayat sampai dibuka**, dengan API expander
   state yang didukung versi terpasang. Ini menghindari sekitar 1,64 detik
   pekerjaan cold yang sudah terukur dan pemuatan frontend tabel tersembunyi.
   Angka penghematan end-to-end belum boleh dijanjikan sebelum implementasi
   dan pengukuran ulang terarah. Tidak mengubah query/NPF/role.
2. Jika masalahnya menunggu angka final, evaluasi preferensi gerak yang lebih
   singkat/nonaktif. Itu hanya mengurangi sekitar setengah detik presentasi;
   **tidak menyelesaikan jeda munculnya panel pertama**.
3. Untuk jeda awal yang tersisa, ambil pengukuran sesi pengguna di bawah
   sebelum mengubah bootstrap, cache, observer atau arsitektur. Mempertahankan
   placeholder sampai komponen benar-benar siap dapat mengurangi kesan kosong,
   tetapi belum terbukti mempercepat data; jangan menjadikannya penutup masalah.

Bukti **cukup untuk mulai perbaikan lokal expander Riwayat**, jika tahap
implementasi berikutnya diizinkan. Untuk perubahan bootstrap/observer atau
perbaikan kelambatan umum pada sesi pengguna, bukti belum cukup: diperlukan
satu rekaman pengguna pada halaman yang paling terasa lambat, pertama dan ulang.
Tidak ada perbaikan aplikasi yang dilakukan pada tahap diagnosis ini.

## Mengukur pada browser pengguna tanpa password

Jika port 8501 belum aktif, jalankan dari direktori proyek:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

1. Login sendiri seperti biasa; jangan membagikan password. Lepaskan DevTools
   dari jendela agar tidak mengubah viewport yang sedang diukur.
2. Salin isi [browser_display_probe.js](diagnostics/browser_display_probe.js)
   ke DevTools Console/Snippet, lalu jalankan sekali.
3. Klik menu yang terasa lambat; ulangi sekali. Scroll seperti penggunaan
   biasa dalam 12 detik per kunjungan. Probe tidak melakukan scroll otomatis
   atau mengubah animasi. Cukup satu halaman sasaran, bukan semua halaman.
4. Ambil hasil:

```javascript
copy(JSON.stringify(window.BMTDisplayProbe.report(), null, 2))
```

Output hanya halaman yang dikenali, waktu, viewport/DPR, status gerak dan
versi runtime. Tidak merekam isi input/form, identitas, rekening, angka KPI,
SQL atau cookie; tidak mengirim hasil ke jaringan. Grafik/tabel di bawah
viewport tetap belum tercatat terlihat sampai benar-benar di-scroll.
Probe tetap mengamati scroll setelah panel awal siap. `awaiting_scroll` dan
`unseen_components` menunjukkan bagian yang belum terlihat; jika tidak
di-scroll, `visibility_wait_expired` bukan bukti loading 12 detik.
`first_settled_ms` menandai tahap siap awal, sedangkan visibilitas grafik/tabel
dapat lebih lambat karena waktu pengguna menggulir. `cancelled` berarti
pengukuran dihentikan oleh navigasi berikutnya, bukan error aplikasi.
`data_read_ms` browser sengaja `null`: browser saja tidak mengetahui kapan
fetch database terakhir selesai. Itu memerlukan korelasi server seperti tes
sintetis, bukan menyamakan status `notRunning` dengan akhir query.

Hentikan probe setelah selesai:

```javascript
window.BMTDisplayProbe.stop()
```

## Berkas dan integritas

Hanya script diagnostik dan dokumen ditambahkan: `diagnose_display_server.py`,
`diagnose_display_browser.py`, `check_public_display_source.py`,
`summarize_display_diagnosis.py`, probe browser dan laporan ini.
Folder bukti `docs/screenshots/display-diagnosis/` diabaikan Git. Folder
`on-incomplete`, `on-probe-debug` dan `probe-debug` tidak dipakai untuk hasil
akhir karena penantian/scroll probe saat itu belum benar.

Hasil akhir integritas, hash sumber, produksi/Excel serta pembersihan
kredensial tes dicatat pada `screenshots/display-diagnosis/integrity-final.json`.

Pemeriksaan lanjutan 27 Oktober memakai ulang semua 72 sampel dan 10 navigasi
terarah tersebut, tanpa navigasi BI baru. HTTP health port 8501 diperiksa
ulang baca-saja di luar sandbox dan masih `ConnectionRefusedError`; tidak
ada proses yang dihentikan pada kelanjutan ini. Detail ada pada
`screenshots/display-diagnosis/port-check-final.json`. Script probe saja
diperbaiki agar scroll manual setelah kesiapan awal tetap dapat dicatat;
kode aplikasi tidak berubah.

Perbaikan probe diperiksa dengan self-test Node memakai DOM sintetis:
pengamatan tidak berakhir saat grafik masih di bawah viewport, scroll
kemudian tetap tercatat, dan tidak melakukan scroll selama 12 detik tidak
dilabeli loading 12 detik. Ini pemeriksaan alat ukur, **bukan pemeriksaan BI
melalui browser pengguna**. Sintaks JavaScript dan kompilasi script Python
juga diperiksa; tidak mengulang 36 navigasi per kondisi.

Fingerprint akhir cocok untuk 14 tabel `bi_bmt`, tujuh Excel raw, dan sembilan
berkas sumber aplikasi yang dicatat sebelum diagnosis. Kredensial browser
sintetis sementara sudah dibersihkan setelah scan artefak teks. Tidak
menghapus akun/riwayat database tes, mengubah kebijakan keamanan, atau
menjalankan ulang navigasi BI pada kelanjutan ini.

## Implementasi lanjutan berdasarkan probe pengguna

Lihat [RENDER_FIXES.md](RENDER_FIXES.md): lazy rendering Riwayat sudah
diimplementasikan, biaya source-watcher pada callback akhir dibuktikan di
database tes, serta peluncur runtime resmi disediakan tanpa mengubah mode
pengembangan atau keamanan. Laporan diagnosis di atas adalah kondisi sebelum
perbaikan; tidak lagi berarti pekerjaan expander masih tertunda.
