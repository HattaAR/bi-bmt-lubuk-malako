# Beranda Pimpinan — pilot redesign 29 Oktober 2026

**Digantikan 13 November 2026:** pemetaan/visual aktif mengikuti
[PORTFOLIO_SUMMARY.md](PORTFOLIO_SUMMARY.md). Dokumen ini mempertahankan bukti
pilot lama; navigasi Kualitas terpisah dan grafik pilot tidak lagi menjadi
susunan halaman aktif. Rumus data tidak berubah.

Penyempurnaan animasi sesudah pilot: [HOME_MOTION.md](HOME_MOTION.md).
Durasi 450 ms dalam catatan pilot di bawah digantikan ritme khusus Beranda;
layout/warna dan seluruh stylesheet tetap dipertahankan.

Status: Beranda siap untuk tinjauan pengguna setelah verifikasi akhir
29 Oktober 2026. Desain baru tidak diterapkan ke halaman pimpinan lain,
admin, atau login. Tidak ada commit/push.

## Referensi dan pemetaan keputusan

PNG `Cuplikan layar 2026-10-29 113401.png` adalah referensi desain UI utama,
menggantikan acuan visual lama khusus pilot ini. Karakter yang diadaptasi:
sidebar abu-abu ramping, kanvas putih, aksen teal, satu visual dominan dan
panel pendukung, empat KPI ringkas, serta tabel bersih. AI, ekspor, langganan,
pertumbuhan, kamera/zoom, dan fitur contoh tidak disalin.

`animasi.mp4` berhasil didekode oleh Chrome lokal: 19,533 detik, 768×576.
Lima frame di `docs/screenshots/home-redesign/reference-video/` menunjukkan
grafik kategori/blok, pergantian metrik, dan pembukaan detail. Adaptasi terbatas
pada fade/pergeseran pendek, counter, dan reveal grafik. Tidak mengambil
angka, tren waktu, label kesehatan, atau gerakan kamera dari video.

DOCX yang benar-benar dibaca:
`D:\SISTEM INFORMASI\Tugas Akhir\Tabel Keputusan.docx`.
Pada kelanjutan verifikasi, pengguna mengonfirmasi bahwa nama
`Tabel Keputusan(2).docx` adalah pengiriman ulang dari lokasi tersebut,
bukan sumber lokal berbeda. Pencarian Downloads, Documents, Desktop,
OneDrive Documents/Desktop, dan direktori TA hanya menemukan satu sumber.
Ini konfirmasi sumber pengguna, bukan klaim membandingkan byte dua file.
SHA-256 file: `e74ea63c243ed2daed1835a69905eb1aaec7b1dfe6f10cf500424bc0d1f8139a`;
hasil penelusuran/hash isi tersimpan di `doc-sources.json` pada folder bukti.
Tujuh kebutuhan keputusan dibaca dari tabel; tidak mengubah definisi proyek.

| Kebutuhan keputusan | Informasi aktual | Visual Beranda | Tindakan tersedia |
|---|---|---|---|
| Menentukan fokus pemeriksaan portofolio | Jumlah/outstanding dan porsi L/KL/D/M/unknown | Batang kategori dominan; pilihan jumlah kontrak/outstanding; panel komposisi pendukung | Kualitas Portofolio |
| Memahami ukuran portofolio dan pokok tertunggak | Kontrak aktif, outstanding, tunggakan pokok, kontrak menunggak | Empat KPI ringkas, nilai penuh melalui tooltip | Filter marketing/sektor; reset; Pemantauan |
| Menilai porsi outstanding KL/D/M | NPF dari nominal dalam cakupan yang sama; kontrak KL/D/M terpisah dari menunggak | KPI NPF dan komposisi tanpa label sehat/aman | Kualitas Portofolio |
| Memilih record untuk diperiksa | Daftar anonim menurut tunggakan terbesar dan alasan faktual | Tabel cuplikan pemeriksaan | Semua pemantauan → detail nyata |
| Konsentrasi, beban marketing, historis, simulasi, tren | Layanan masing-masing halaman yang sudah tersedia | Tidak dipaksakan menjadi panel Beranda | Navigasi resmi ke halaman terkait |

Perbedaan dokumen yang dipertahankan secara eksplisit:

- DOCX menyebut SQLRESULT1 **atau** ekspor aktif yang ditetapkan. AGENTS/PRD
  sudah menetapkan file 1 sebagai aktif, SQLRESULT1 hanya kamus. Tidak diubah.
- Tunggakan margin disebut dalam DOCX, sedangkan sumber saat ini seluruhnya
  nol/tidak terverifikasi untuk indikator. Tidak ditambahkan sebagai KPI baru.
- DOCX memberi NPF syarat konfirmasi definisi BMT. UI tetap memakai definisi
  implementasi terdokumentasi: outstanding KL+D+M / outstanding cakupan ×100%,
  tanpa menyatakan sebagai penetapan kesehatan resmi lembaga.
- Posisi terhadap jatuh tempo/hari tunggakan, kategori prioritas resmi, dan
  tren tidak dibentuk saat tanggal posisi unknown atau aturan belum tersedia.
- Simulasi total kewajiban/margin/selisih akad lama pada DOCX belum didukung;
  simulasi tetap pokok bulanan saja pada halaman terpisah. Tenor/pola angsuran,
  median historis, dan tab marketing tambahan bukan bagian redesign Beranda.

## Implementasi terbatas

`pages/executive/home.py` tetap melakukan guard dan satu tindakan pembacaan
terlindungi `read_executive_kpis(include_context=True)`. Publikasi, kamus,
filter, komposisi, dan cuplikan pemeriksaan berasal dari snapshot yang sama.
Tidak ada query, pembacaan Excel, atau rumus KPI baru di UI.

Presentasi berada di `src/ui/executive/home.py`. CSS baru
`assets/css/home_redesign.css` hanya aktif ketika `.st-key-home_redesign`
ada; selector sidebar/body ikut mensyaratkan marker tersebut. Halaman lain
dan login tidak dimigrasikan. URL, key filter/metric, sidebar, serta logout
tetap memakai komponen dan navigasi resmi yang ada.

Grafik utama membandingkan **kategori**, bukan waktu. Tinggi batang memakai
persentase hasil layanan; axis 0–100%. Nominal, jumlah, persentase, serta tooltip
menjelaskan cakupannya. Panel kanan memakai komposisi outstanding yang sama.
Pada ruang konten sempit panel pendukung turun dan KPI menjadi dua kolom.
Tabel dapat digeser hanya di dalam wadahnya. Tombol detail palsu tidak dibuat;
tautan Pemantauan membuka daftar/detail yang sudah tersedia.

Pengendali tunggal `assets/js/motion.js` diberi target/format **opt-in** untuk
Beranda: 450 ms, rupiah ringkas/persen/integer, fade dan translateY 6 px, grow
batang serta reveal komposisi. Target halaman lain tetap memakai perilaku
lama. Tidak menambah controller, observer, timer, query per frame, atau waktu
tunggu data. Nilai final dari formatter Decimal tetap ada untuk pembaca layar;
teks antara hanya visual. Reduced-motion, pembatalan, dan deduplikasi rerun
tetap memakai mekanisme existing.

## Verifikasi

Lihat hasil browser, screenshot sebelum/sesudah, frame transisi, dan rekaman
di `docs/screenshots/home-redesign/`. Pengujian memakai `app.py` asli,
login Argon2id normal, database sintetis terpisah, dan port 8536. Utilitas
yang dipelihara berada di `scripts/home_redesign_fixture.py`,
`scripts/check_home_redesign.py`, `scripts/inspect_home_reference.py`,
`scripts/encode_home_motion.py`, dan `scripts/check_home_recording.py`.
Tidak menggunakan bypass autentikasi.

### Pemeriksaan yang selesai

- **16 tes terarah sebelumnya tetap digunakan:** 3 kontrak presentasi baru,
  4 tes motion/markup, dan 9 regresi Beranda/guard. Sembilan regresi mencakup
  kombinasi/reset, kosong/nol/unknown, gagal/tanpa publikasi, snapshot saat
  pointer berubah, aturan daftar/privasi, pergantian ukuran grafik, logout,
  akses langsung, serta pencabutan role. Log 9 tes: `targeted-tests.log`
  (11,860 detik). Tidak mengulang seluruh suite pada kelanjutan akhir ini.
- **Chrome melalui app.py asli:** screenshot sebelum/sesudah pada 1366×768
  DPR 1, 1440×900 DPR 1, dan 982×776 **CSS px** DPR 1,25. Raster pada DPR
  1,25 lebih besar dari viewport CSS; tidak memakai CSS zoom/scale.
  Login normal sintetis, filter/reset, kombinasi, pergantian metrik, sidebar
  buka/tutup, navigasi/detail Pemantauan, dan logout lulus.
- **State/motion:** hasil filter cepat terakhir dibandingkan dengan layanan
  KPI untuk ID marketing yang dipilih; nilai lama tidak menjadi hasil akhir.
  Empat counter berakhir tepat pada teks formatter. Rerun pencarian menu
  mempertahankan instance controller dan jumlah animasi yang sudah dimulai;
  hover/fokus tidak memulai ulang. Reduced-motion langsung memakai nilai final.
- **Kontrol saat animasi aktif:** aksi pergantian metrik diselesaikan dalam
  321,7 ms pada pemeriksaan tambahan, dengan 4 animasi aktif **saat klik**.
  Angka ini waktu aksi kontrol, bukan waktu navigasi atau waktu query.
- **Regresi tambahan yang baru dituntaskan:** Beranda ↔ Kualitas diulang dua
  kali per viewport (6 pengukuran). Logo terkena hit-test/terlihat, tidak ada
  overflow main, dan nilai akhir tetap benar. Lebar panel utama/pendukung:
  711,1/346,9 px pada 1366; 760,8/371,2 px pada 1440; 692/692 px bertumpuk
  pada 982. Tidak ada panel yang menyempit setelah kunjungan ulang.
- **Dampak motion.js pada halaman lain:** counter persen dari nol, nilai final,
  serta reveal komposisi Kualitas, treemap Konsentrasi, dot plot Marketing,
  dan batang Marketing terverifikasi di browser dengan desain lama. Cabang
  non-pilot tetap memakai durasi/perilaku lama. Grafik historis belum tersedia
  pada fixture ini sehingga tidak diklaim diuji visual; branch grow vertikal
  diuji pada batang Beranda dan tidak diubah untuk halaman legacy.
- **Kontras/fokus/font:** 28 sampel teks lulus, minimum 5,67:1. Fokus keyboard
  solid 2 px dan Inter lokal terkonfirmasi sebagai font platform kustom.
  Ini pemeriksaan terarah, bukan sertifikasi aksesibilitas menyeluruh.
- **Isolasi:** computed background/ukuran shell Kualitas dan admin cocok dengan
  baseline; logout mengembalikan offset main ke 0 dan marker pilot hilang.
  CSS halaman lain dan login juga identik secara hash dengan baseline.
- **GIF:** 10 frame hasil penggabungan capture identik, 1440×900, durasi sekitar
  3,615 detik. Pillow membuka file sebagai animasi; Chrome berhasil mendekode
  dan dua screenshot compositor membuktikan frame berubah. Ini rekaman
  tersampel dari aplikasi asli, bukan video real-time/60 fps. Percobaan WebM
  sebelumnya tidak memuat frame dan tidak dipakai sebagai bukti.
- **Kompilasi/kontrak:** 8 berkas Python terkait berhasil dikompilasi, semua
  key Beranda awal tetap, dan `git diff --check` bersih. Perubahan source
  halaman lain/auth/layanan dicek melalui fingerprint baseline.

Bukti utama: `after/browser.json`, `after/actions-final.json`,
`after/regression-final.json`, `after/transition-frames.json`,
`after/motion-final.json`, `after/recording.json`, `after/gif-browser.json`,
dan `contracts-final.json`.

### Waktu tampilan dan batas perbandingan

Fixture dan viewport 982×776 DPR 1,25 yang sama; waktu dalam ms sejak klik
menu Kualitas → Beranda. Dua observasi, **bukan median atau cold-start**.
"Pertama terukur" sudah didahului login/capture/navigasi, bukan koneksi pertama.

| Kunjungan terukur | KPI terlihat lama → baru | Grafik terlihat lama → baru | Tabel terlihat lama → baru | Python selesai baru | Animasi selesai lama → baru |
|---|---:|---:|---:|---:|---:|
| Pertama terukur | 377,1 → 455,1 | 390,4 → 418,4 | 390,4 → 455,1 | 436,9 | 924,2 → 938,5 |
| Ulang | 173,0 → 234,4 | 242,3 → 196,8 | 242,3 → 234,4 | 226,7 | 776,0 → 718,1 |

Pada desain baru KPI berada di bawah grafik/panel, sehingga probe melakukan
scroll terkontrol ke KPI lalu tabel. Desain lama menempatkan KPI di atas.
Posisi, scroll, dan sampel yang sedikit membatasi perbandingan waktu terlihat;
hasil tidak membuktikan perbaikan performa keseluruhan. Header pada probe lama
digate oleh keberadaan KPI sehingga tidak dipakai sebagai pengukuran header
independen. Waktu query terakhir tidak dapat diturunkan dari probe browser dan
tidak diarang. Konten sudah tersedia sebelum animasi selesai; kontrol diuji
melalui aksi nyata selama animasi, bukan hanya disabled=false atau URL berubah.
Tidak ada delay/overlay pemuatan baru, kebijakan TLS/query/auth tidak berubah.

### Integritas dan cleanup

`integrity-after.json` mengonfirmasi digest seluruh isi bi_bmt dan hash berkas
terlindungi cocok dengan baseline: raw Excel, dev.cmd, app.py, auth, layanan
database/ETL, CSS lama, font/aset, dan seluruh halaman selain Beranda.
Perubahan `motion.js` disengaja dan dibatasi target opt-in; regresinya dicatat
di atas. Seluruh penulisan fixture hanya pada database pengujian.
Server milik tugas pada port 8536 dihentikan melalui marker fixture miliknya;
dua akun sintetis dinonaktifkan dan `tests/.home-redesign-secret.json` dihapus.
Server pengguna tidak dihentikan, tidak ada perubahan publikasi produksi.

## Hasil untuk tinjauan dan batas desain

- [Beranda sebelum, 1440](screenshots/home-redesign/before/home-1440.png) →
  [Beranda sesudah, 1440](screenshots/home-redesign/after/home-repeated-1440.png).
- [1366](screenshots/home-redesign/after/home-repeated-1366.png),
  [982 CSS px](screenshots/home-redesign/after/home-repeated-982.png),
  [tabel](screenshots/home-redesign/after/home-table-1440.png).
- [Rekaman GIF tersampel](screenshots/home-redesign/after/home-motion.gif).

PNG baru tidak disertai HTML; ukuran diadaptasi dari komposisi gambar dan
komponen native, bukan diklaim berasal dari spesifikasi HTML baru. Referensi
disimpan di `references/pimpinan/beranda_redesign_20261029/`. Grafik kategori
menggantikan visual tren penjualan; panel kepuasan pelanggan, AI, ekspor, dan
langganan tidak disalin karena tidak ada fitur/data sepadan. Detail dibuka
melalui halaman Pemantauan yang sudah ada. Komponen native Streamlit melakukan
rerun, bukan transisi SPA serentak; pengendali animasi ringan hanya menangani
presentasi. Grid perlu menetralkan lebar inline st.columns pada **pilot saja**.

Screenshot memakai data sintetis, bukan portofolio aktual. Tidak ada tes ponsel
sesuai lingkup, atau klaim seluruh transisi mulus/lebih cepat. Verifikasi pilot
sudah selesai; tahap desain halaman lain menunggu tinjauan pengguna.

Dari root proyek, jalankan `.\dev` (Windows menyelesaikannya ke dev.cmd yang
tetap), buka `http://127.0.0.1:8501`, lalu login dengan akun executive sendiri.
Jika proses runtime lama masih berjalan, restart proses **milik sendiri** sekali
agar perubahan source/cache aset dimuat; agent tidak melakukannya pada server
pengguna. Hentikan peninjauan pada Beranda sebelum menyetujui migrasi lain.
