# Model & Metodologi

## Istilah UI — 8 November 2026

Detail Pemantauan memakai label **Skor model untuk keterlambatan penyelesaian**,
berupa desimal belum dikalibrasi. Skor bukan label kelas, persentase peluang
terlambat tervalidasi, kolektibilitas, atau dasar daftar Perlu Ditinjau.
Pada evaluasi: kelas 1 = penyelesaian setelah jatuh tempo awal; kelas 0 =
penyelesaian sebelum atau tepat jatuh tempo awal. Bukan keterlambatan angsuran
bulanan. Panduan unduhan dan penjelasan target memakai definisi yang sama.
Lihat [MODEL_UI.md](MODEL_UI.md). Status aktivasi lokal terbaru ada pada
[MODEL_LOCAL_ACTIVATION.md](MODEL_LOCAL_ACTIVATION.md); bagian berikut merekam
riwayat tahap implementasi sebelumnya.

## Integrasi UI terkontrol — 8 November 2026

Evaluasi historis LightGBM enam fitur kini ditampilkan dari registry metadata
ber-hash terverifikasi, hanya Data Uji; algoritma/mode lain tidak diisi tanpa
bukti. Analisis Model pada dialog Pemantauan memerlukan opt-in konfigurasi dan
database eksplisit, default nonaktif. Skor belum dikalibrasi dan tidak mengubah
KPI/kolektibilitas/prioritas. Implementasi, pengujian sintetis dan batasnya ada
di [MODEL_UI.md](MODEL_UI.md). Tidak ada scoring atau penulisan produksi.

## Layanan terisolasi — 8 November 2026

[MODEL_INFERENCE.md](MODEL_INFERENCE.md) mencatat layanan prediksi terpusat yang
diuji pada environment integrasi terpisah. Tidak disambungkan ke tab/dashboard,
tidak memberi skor aktif atau menyimpan prediksi. Bukti raw Colab tetap delapan
sampel; pemeriksaan tambahan raw historis lokal menghasilkan fitur/label seluruh
split yang hash-nya cocok. Ini bukan bukti semua kolom raw Colab identik atau
probabilitas terkalibrasi. Tanggal revisi unknown tetap keterbatasan, dan input
invalid/di luar training/revisi tanpa tanggal awal terverifikasi tidak diberi skor.

## Verifikasi lokal–Colab — 5 November 2026

Lihat [MODEL_COLAB_VERIFICATION.md](MODEL_COLAB_VERIFICATION.md): seluruh 742
prediksi kelas/skor uji cocok dengan model lokal, serta delapan contoh raw → fitur
→ prediksi cocok. Lima metrik dan confusion matrix dihitung ulang. Bukti berasal
dari pemulihan model ekspor/split, sesuai penjelasan pengguna; tidak menyatakan
sesi Colab asli masih hidup. Hash berkas ZIP/model cocok; hash CSV asli train
2.966/test 742 juga dihitung ulang independen dan cocok pada penyelesaian
8 November 2026. Urutan, indeks, dtype dan alignment label dipertahankan.
Belum memverifikasi seluruh
raw uji atau probabilitas terkalibrasi, dan tidak mengaktifkan skor/metrik UI.

## Pembaruan teknis — 4 November 2026

Konfirmasi pengguna atas kesamaan definisi/satuan tenor, nominal, margin dan
jatuh tempo dicatat di [MODEL_READINESS.md](MODEL_READINESS.md), dengan riwayat
perubahan jatuh tempo tetap belum diketahui. Venv audit terpisah kini memuat
paket versi ekspor; pemeriksaan estimator fitted, enam fitur, kelas, parameter,
binary objective dan 50 tree lulus. Transformasi dan inferensi sintetis lulus,
tetapi parity Colab dan verifikasi split/evaluasi penuh masih tertunda. Python
audit 3.13.9 berbeda patch dari ekspor 3.13.18. Tidak mengaktifkan skor atau
metrik eksperimen pada UI. Catatan November 3 dan Oktober di bawah adalah
riwayat status pada saat pemeriksaan tersebut.

## Pembaruan bukti — 3 November 2026

Artefak kandidat LightGBM enam fitur kini tersedia di models/lightgbm_6fitur.
Hash model cocok dengan metadata; CSV dan confusion matrix konsisten secara
aritmetika. Audit baru: [MODEL_READINESS.md](MODEL_READINESS.md). Environment
aplikasi belum memiliki LightGBM/scikit-learn/SciPy dan berbeda versi NumPy/
Pandas; estimator belum dimuat dan skor tetap tidak aktif. Dari 427 record aktif,
426 lolos syarat numerik, bukan persetujuan scoring: kesamaan satuan dan makna
fitur masih perlu konfirmasi. Bagian inventaris kosong di bawah adalah catatan
audit/redesign Oktober, bukan status artefak terkini. UI dan layanan metodologi
tidak diubah untuk mengaktifkan hasil eksperimen dalam tugas audit ini.

## Redesign 31 Oktober 2026

Tiga tab dan key yang sudah ada dipertahankan: Penggunaan Skor, Evaluasi Model,
Data & Definisi. Shell putih–teal/Inter lokal terbaru diaktifkan hanya lewat
marker `methodology_redesign`. Bagian awal sekarang menjelaskan fungsi analisis
BI dalam tabel ringkas: kondisi aktif, pemantauan, historis selesai, simulasi,
dan tren antarposisi. Tautan kontekstual menuju halaman nyata Kualitas,
Pemantauan dan Simulasi. Tidak ada grafik dekoratif, training atau aktivasi skor.

Tab Data mempertahankan pencarian definisi; penjelasan membedakan tunggakan,
kontrak menunggak, kontrak KL/D/M, pembilang/penyebut NPF, cakupan filter dan
publikasi. Simulasi dijelaskan sebagai pokok bulanan saja dengan pembulatan
turun Rp0,01 dan sisa pembayaran terakhir. Detail validasi/tanggal/publikasi
tetap melalui expander. Tab evaluasi hanya menjelaskan OOF/data uji/temporal;
25 sel metrik tetap `None`/“—”, bukan nol atau hasil pengujian.

### Bukti dan konflik dokumen

Inventaris workspace diperiksa ulang: folder `models` kosong, `notebooks` tidak
tersedia; pencarian artefak/notebook/hasil evaluasi yang relevan, termasuk berkas
ignored di luar venv/test/reference, tidak menemukan hasil terverifikasi.
`evidence-audit.json` mencatat `not_found`, `files=[]`, `scoring_enabled=false`.
Tidak memuat pickle/joblib, menjalankan notebook, membaca Excel, atau membuat
hasil evaluasi. Definisi penelitian lima algoritma berasal dari PRD/DESIGN,
bukan bukti kelima algoritma telah dilatih atau dipilih.

Model terpilih, fitur, preprocessing, threshold, jumlah sampel, konfigurasi,
tanggal pelatihan, metrik dan kalibrasi tetap belum dapat diverifikasi. Jika
berkas kandidat kelak muncul, status hanya menjadi belum diverifikasi;
nama/path kandidat tidak ditampilkan di UI dan tidak mengaktifkan metrik/skor.
Tidak mengambil klaim target 0,70, pemenang, atau fitur contoh dari HTML.

Ketidaksinkronan yang ditemukan: pembukaan `DATA_ARCHITECTURE.md` masih memuat
catatan lama bahwa aktif belum dipublikasikan ke produksi. Pembacaan pointer
aktual pada baseline tugas menunjukkan publikasi aktif tersedia dengan status
tanggal posisi unknown. UI menggunakan layanan pointer aktual, bukan catatan
status lama; aturan data/rumus dan dokumen arsitektur tidak diubah pada redesign.
Referensi Data juga menempatkan SQLRESULT1 sebagai aktif; aturan proyek tetap
1.XLS aktif, SQLRESULT historis, SQLRESULT1 kamus. Tidak menyalin salah peran itu.

Sumber penjelasan yang dicocokkan: `src/database/active_kpis.py` (pembilang NPF,
zero/unknown, cakupan), `src/database/monitoring.py` (OR tanpa penggandaan),
`src/etl/historical.py` (tanggal valid dan kelas penyelesaian),
`src/services/simulation.py` (Decimal/kalender/pembayaran terakhir), serta PRD,
AGENTS, `kpi_definitions.md` dan dokumentasi data. Tidak mengubah layanan-layanan
perhitungan tersebut. Status model dan definisi ada di `src/services/methodology.py`.

### Lazy rendering, unduhan, animasi

Tab memakai API `.open`/`on_change='rerun'` Streamlit terpasang. Setiap expander
teknis juga memakai `.open`; HTML fitur/konfigurasi/metrik/dates/pipeline hanya
dibentuk saat dibuka. Snapshot sumber/status posisi dari pembaca read-only yang
sama, dengan guard executive setiap rerun; tidak menampilkan detail koneksi.

Unduhan **Dokumentasi Model** tetap berfungsi tetapi kini berisi panduan pimpinan
yang dibentuk dari definisi layanan (`public_documentation`), bukan dokumen
teknis repository ini. Berkas UTF-8 aktual 4.103 byte sudah diunduh dan dibuka;
isinya cocok dengan sumber, tanpa path internal, kredensial/nilai rahasia fixture,
data pribadi, atau metrik evaluasi buatan. Sumber file Excel disebut sebagai
identitas sumber, bukan path lokal. Bukti: `download-audit.json`.

Kemunculan bagian/detail memakai controller motion yang sama (240 ms), tanpa
observer/timer/controller tambahan. Tidak memberi penanda animasi pada metrik
evaluasi atau menggerakkan baris/teks per karakter. Rerun expander biasa tidak
memutar ulang panel. Reduced-motion langsung final. Fokus keyboard teal scoped
dipastikan dari computed styles: outline solid rgb(22,119,107), shadow none.

### Hasil pemeriksaan redesign

- 14 kasus tes unik lulus **secara kumulatif**. Putaran awal: 13 lulus, satu
  gagal karena metadata ekspor kosong belum tertulis pada kondisi tanpa
  publikasi. Metadata diperjelas; hanya kasus tersebut diulang dan lulus.
  Bukti awal tetap disimpan (`unit-integration.json`), koreksi di
  `unit-missing.json`, ringkasan kumulatif `unit-final.json`. Tidak melonggarkan
  assertion atau mengulang seluruh suite proyek.
- Tes meliputi bukti hilang/tidak tepercaya tanpa deserialisasi, definisi dan
  pencarian, unduhan tanpa path, tiga tab, expander lazy closed/open, guard
  admin/anonim/pencabutan role, tanpa publikasi/error aman serta helper motion.
- Browser memakai **app.py asli**, login Argon2id sintetis, database terpisah,
  port 8546. Ketiga tab, semua penjelasan evaluasi, pencarian/reset/hasil kosong,
  detail lazy, tautan kontekstual, unduhan, keyboard/fokus, sidebar, logout dan
  admin/direct access diperiksa. Tidak ada bypass autentikasi aplikasi.
- 1366×768 DPR 1, 1440×900 DPR 1 dan 982×776 DPR 1,25: Inter lokal termuat,
  logo terlihat, sidebar berfungsi dan overflow horizontal halaman nol. Tabel
  memakai scroll lokal. 174 sampel kontras minimum 5,09:1. Label unduhan yang
  sempat terpotong pada 982 px dirapikan tanpa mengubah layout halaman lain.
- Pemeriksaan awal yang mengandalkan klik sintetis React Aria/selector href
  berawalan `/` diganti klik pointer nyata dan href relatif native yang terukur.
  Itu perbaikan harness; aplikasi tidak diberi bypass/perubahan URL.
- Regresi terarah animasi Beranda, donut Kualitas, Riwayat & Tren, serta isolasi
  CSS logout/login lulus setelah mode methodology ditambahkan pada motion.
  Data/filter/snapshot/KPI, role, URL, Excel dan database produksi tidak diubah.

Bukti lokal di `docs/screenshots/methodology-redesign/`: `browser-progress.json`,
`browser.json`, `focus-styles.json` (diagnosis sebelum perapian), `final-shots.json`,
`final-guide-{1366,1440,982}-full.png`, `final-model-detail-1440-full.png`,
`final-evaluation-1440-full.png`, `final-evaluation-detail-1440-full.png`,
`final-definitions-1440-full.png`, `final-data-detail-1440-full.png`.
Screenshot full mempertahankan lebar/DPR; tinggi capture diperpanjang untuk
menampilkan seluruh isi. Gambar menggunakan akun/sumber sintetis, bukan UAT.

Skrip terpelihara di `scripts/{methodology_redesign_fixture,
check_methodology_redesign,run_methodology_redesign_tests}.py`, tes tambahan
`tests/test_methodology_redesign.py`. Checker visual 26 Oktober menguji desain
lama; untuk redesign gunakan checker baru. Tidak menambah dependensi.

Untuk melihat: `./dev`, login executive, buka Model & Metodologi. Mode runtime
memerlukan restart manual server pengguna agar perubahan dimuat; tugas ini
tidak menghentikan server pengguna atau mengubah dev.cmd.

Batasan: belum ada eksperimen/model terverifikasi di workspace dan belum ada
integrasi skor. Tidak menguji UAT atau ponsel, tidak melakukan benchmark
performa menyeluruh, dan tidak memuat/memublikasikan historis produksi.
Bagian berikut merupakan riwayat dan dasar implementasi sebelum redesign.

Integritas akhir lulus (`integrity-after.json`): fingerprint isi `bi_bmt`, Excel
raw, dev.cmd, login/auth, entrypoint, perhitungan KPI/ETL/publikasi serta halaman
dan aset lain yang dilindungi identik baseline. Inventaris model tetap kosong.
`cleanup.json`: akun sintetis database browser dan tiga database runner
dinonaktifkan, berkas rahasia sementara dihapus setelah pemindaian bukti,
Chrome milik pengujian ditutup, dan port 8546 tidak lagi listen. Tidak menghapus
riwayat/dataset tes, commit/push, atau menghentikan server pengguna.

File implementasi pada tugas ini: `src/ui/executive/methodology.py`,
`src/services/methodology.py` (glosarium/panduan, bukan rumus data),
`assets/css/methodology.css`, opt-in `assets/css/executive_modern_shell.css`,
target/mode scoped dalam `assets/js/motion.js`; ditambah tiga skrip fixture/
checker/runner, tes tambahan, DESIGN dan dokumentasi terkait. Kompilasi modul
terarah dan `git diff --check` lulus; pesan LF/CRLF merupakan peringatan Git.

Halaman informatif executive dengan tiga tab: Penggunaan Skor, Evaluasi Model,
Data & Definisi. Referensi desain UI memakai pasangan screen.png/code.html di:

- references/pimpinan/model_metodologi_penggunaan/
- references/pimpinan/model_metodologi_evaluasi/
- references/pimpinan/model_metodologi_data_definisi/

Inter lokal, sidebar, autentikasi dan layanan BI bersama dipertahankan. Ini
dokumentasi metodologi dan status ketersediaan bukti, bukan implementasi scoring.

## Audit sumber hasil model — 26 Oktober 2026

Pencarian seluruh workspace, termasuk berkas ignored dan dengan mengecualikan
venv/aset, tidak menemukan notebook .ipynb, model serialisasi, hasil evaluasi,
metadata fitur, atau konfigurasi eksperimen. Folder models ada tetapi kosong;
notebooks tidak tersedia. Dokumen arsitektur model_versions/model_scores adalah
rancangan, bukan bukti implementasi/pelatihan. Kode src/pages tidak mempunyai
loader/inference/scoring aktif. Tidak membuat kesimpulan tentang berkas di luar
workspace, atau bahwa algoritma belum pernah diteliti.

Karena itu model terpilih, versi, tanggal pelatihan, urutan/satuan fitur,
preprocessing, metode tuning, threshold, ukuran sampel, dependensi eksperimen,
metrik OOF/uji/temporal dan kalibrasi **belum dapat diverifikasi**. Nilai ditampilkan
—/None, bukan 0 atau hasil contoh. Nama lima algoritma berasal dari PRD/DESIGN:
Decision Tree, Random Forest, XGBoost, LightGBM, SVM. Ini daftar penelitian,
bukan pernyataan bahwa masing-masing telah dilatih atau diuji.

`src.services.methodology.inspect_evidence` hanya menginventarisasi nama berkas
di models/notebooks; tidak mengeksekusi notebook, memuat pickle/joblib, membaca
Excel, atau mengambil angka dari output sembarang. Jika berkas baru ditemukan,
status berubah menjadi unverified; tidak otomatis mengaktifkan model/metrik.
Penelaahan dan registrasi hasil terverifikasi adalah pekerjaan lanjutan.

HTML referensi bukan sumber eksperimen. Tidak menyalin klaim metrik 0,70 belum
tercapai, tiga fitur contoh, GridSearchCV atau hyperparameter tanpa bukti.
Pilihan OOF Training / Data Uji / Uji Temporal membuka **penjelasan jenis evaluasi**;
tabel menandai semua hasil belum terverifikasi, tidak menggabungkan metrik atau
memilih pemenang. Sejak redesign 31 Oktober, Download Dokumentasi Model
menyajikan panduan publik pimpinan; dokumen ini tetap catatan teknis proyek.

## Metodologi yang memiliki dasar proyek

Sumber definisi: AGENTS.md §16–18, PRD.md §15–16, DESIGN.md §21,
docs/kpi_definitions.md, docs/HISTORICAL_ANALYSIS.md, serta implementasi
src/etl/historical.py, src/database/active_kpis.py dan src/services/simulation.py.

Target penelitian proyek: SQLRESULT historis, selesai=tgl_akhir_trans dibandingkan
dengan jatuh tempo awal. Kelas 1 bila selesai setelah jatuh tempo; kelas 0 jika
sebelum/tepat waktu. Realisasi, jatuh tempo dan selesai wajib valid; jatuh tempo
dan selesai tidak boleh mendahului realisasi. Kosong/anomali tidak dianggap
tepat waktu. Ini definisi proyek dan analisis historis yang sudah dibuat;
penerapannya dalam eksperimen model belum dapat diperiksa tanpa notebook.

Ketentuan evaluasi proyek: preprocessing hanya dipelajari dari training tiap
fold; fitur, parameter dan threshold dipilih memakai training/OOF; OOF, data uji
dan temporal dipisahkan. OOF untuk seleksi berulang bukan evaluasi independen;
uji yang dipakai berulang untuk keputusan pengembangan perlu dinyatakan
eksploratif. Ini persyaratan, bukan klaim bahwa prosedur sudah dijalankan.
Precision/recall/F1 untuk kelas 1; ROC-AUC memakai skor kontinu. Kalibrasi
memerlukan bukti tersendiri sebelum skor disebut probabilitas tervalidasi.

## Data dan definisi BI

- 1.XLS sumber aktif; sumber aktual pada tab Data mengikuti pointer publikasi,
  dengan file/sheet dari lineage. Kandidat ready bukan fallback publikasi.
- SQLRESULT.XLS adalah historis selesai, dipublikasikan terpisah; tidak digabung
  dengan rekening aktif tanpa kunci yang sah.
- SQLRESULT1.XLS adalah kamus marketing/sektor, hanya kode_group1/2 ke deskripsi.
  Bukan sumber aktif atau periode sebelumnya. HTML referensi disesuaikan di sini.
- NPF = outstanding KL+D+M / total outstanding dalam publikasi dan filter sama
  ×100%. Per marketing, penyebut outstanding marketing itu. Rasio gabungan dari
  total nominal, bukan rata-rata persentase. Tunggakan bukan pembilang NPF.
- Kontrak menunggak (tunggakan>0) berbeda dari KL/D/M. Perlu Ditinjau memakai OR,
  kontrak tidak digandakan. Outstanding tidak ditambah tunggakan lagi.
- Kosong, nol dan unknown dibedakan. NPF tanpa penyebut/kategori lengkap bukan
  0%; <5% tidak otomatis berarti BMT sehat/aman.
- Tanggal posisi berasal dari metadata posisi terkonfirmasi; unknown tidak
  diganti unggah/ekspor/publikasi/realisasi/hari ini. Tren/pengingat berbasis posisi
  tetap terbatas sesuai HISTORY_TRENDS.md.
- Simulasi membagi outstanding ke bulan positif, pembayaran pertama adalah
  tanggal input. Reguler floor Rp0,01, sisa pada akhir; tidak menghitung margin,
  denda, biaya, penghematan akad lama atau perubahan skor/KPI/kontrak.

Status tanggal posisi dan sumber aktif menggunakan layanan read-only existing
`read_history_trends`, satu snapshot per pemuatan. Tidak mengambil KPI contoh atau
membaca Excel saat tab/pencarian berubah. Semua teks sumber di-escape untuk HTML.

## Menjalankan dan menguji

```powershell
.venv/Scripts/python.exe -m streamlit run app.py
$env:BI_BMT_MYSQL_TESTS = '1'
$env:BI_BMT_TEST_DB = 'bi_bmt_test_methodology_suite'
.venv/Scripts/python.exe -m unittest tests.test_methodology -v
```

Pengujian menulis hanya database bi_bmt_test_* dan direktori sementara sintetis.
Pemuatan/publikasi historis produksi, penyediaan bukti eksperimen, verifikasi fitur
dan pipeline untuk aktif, serta integrasi scoring tetap pekerjaan terpisah.
Halaman tidak menjalankan training maupun mengubah akun, publikasi atau data.

## Status verifikasi

Verifikasi 26 Oktober 2026 selesai untuk halaman informatif ini. Tujuh kasus tes
unik lulus secara kumulatif: tiga tes bukti/definisi dan empat tes MySQL/AppTest
(tiga halaman/guard, satu regresi sidebar). Pengujian mencakup bukti hilang,
artefak tidak tepercaya tidak dimuat, metrik None alih-alih nol/pemenang, pencarian
case-insensitive/tanpa hasil, tiga tab, admin-only/anonim ditolak, pencabutan role,
belum ada publikasi, dan error database tanpa detail koneksi.

Perintah awal salah menyebut kelas regresi Beranda: enam tes metodologi lulus,
tetapi satu loader gagal. Nama kelas diperbaiki menjadi ExecutiveHomeTests; tes
regresi dan kondisi tanpa publikasi yang diperkuat lulus (2 tests, 6,382 detik).
Setelah perapian container/teks, hanya tes UI terdampak diulang: 1 test, OK,
4,767 detik. Tidak melonggarkan assertion atau mengulang suite tak terdampak.

Chrome headless menjalankan **app.py asli** pada port uji 8522 dengan akun
Argon2id sintetis dan database bi_bmt_test_* baru; tidak menggunakan bypass.
Alur lengkap lulus: akses URL anonim menampilkan login, navigasi sidebar,
tiga tab, seluruh pilihan penjelasan evaluasi, 25 sel metrik tetap —,
pencarian/reset teks dan hasil kosong, semua expander, unduhan dokumen nyata,
navigasi keyboard, Beranda ↔ halaman ini, Riwayat & Tren, dan logout ke login.
Tidak ada training atau inference yang dijalankan.

Perbandingan dengan ketiga HTML/gambar dilakukan pada 1366×768 DPR 1,
1440×900 DPR 1, dan 982×776 DPR 1,25, visualViewport.scale=1. Semua sembilan
kombinasi tab/viewport lolos pemeriksaan visual final: Inter custom benar-benar
terpakai, judul 28 px, padding panel 24 px, radius 12 px, tinggi tab 42 px, ikon
tab 18 px. Tidak ada overflow horizontal halaman. Tabel dapat bergulir dalam
wadahnya. Sidebar/logo/menu benar-benar terlihat saat dibuka; saat ditutup
main x=0 dan lebar sidebar=0 pada ketiga ukuran.

Inspeksi DOM menemukan indikator garis merah berasal dari React Aria
SelectionIndicator, bukan border tab. CSS dikonsolidasikan sesuai DOM Streamlit
1.66; tidak memakai selector BaseWeb yang tidak berlaku. Padding ol bawaan 32 px
yang menggeser kartu langkah juga dihapus secara scoped. Screenshot Data awal
sempat bergeser saat resize karena fokus pencarian; harness membuang fokus dan
menggulir ke atas sebelum mengambil gambar seluruh halaman. Itu perbaikan
capture, bukan perubahan autentikasi/data. Pemeriksaan visual dan regresi
terdampak saja diulang setelah perapian. Bukti fungsi tersimpan di
`docs/screenshots/methodology/measurements.json`; putaran akhir yang tidak
mengulang fungsi berada di `visual-final.json` dan `layout-checks.json`.

Kompilasi seluruh modul/script terkait lulus. Fingerprint isi 14 tabel bi_bmt
sebelum/sesudah identik:
`17451e2368b46fc8379bb2882362369463d0a070e585107aa3bab4aca31324fb`.
Fingerprint semua file data/raw juga identik. Pembacaan akhir tetap satu laporan
aktif, publikasi 1, 427 fakta, posisi NULL/unknown (ID hasil baca, bukan konstanta).
Tidak ada tabel model/scoring pada skema produksi. Tidak mengubah Excel, akun,
publikasi atau data produksi. Rahasia browser sintetis sementara dihapus sesudah
pengujian. Tidak ada pengujian ponsel atau UAT pengguna.

## Screenshot final

Screenshot memakai data sintetis. Lebar CSS/DPR dipertahankan; screenshot penuh
menambah tinggi untuk merekam seluruh halaman. Pasangan comparison-1440 memakai
1440×2100 CSS px/DPR 1 yang sama untuk aplikasi dan HTML.

| Tab | 1366 px | 1440 px | 982 px / DPR 1,25 |
|---|---|---|---|
| Penggunaan Skor | [Lihat](screenshots/methodology/usage-full-1366.png) | [Lihat](screenshots/methodology/usage-full-1440.png) | [Lihat](screenshots/methodology/usage-full-982.png) |
| Evaluasi Model | [Lihat](screenshots/methodology/evaluation-full-1366.png) | [Lihat](screenshots/methodology/evaluation-full-1440.png) | [Lihat](screenshots/methodology/evaluation-full-982.png) |
| Data & Definisi | [Lihat](screenshots/methodology/data-full-1366.png) | [Lihat](screenshots/methodology/data-full-1440.png) | [Lihat](screenshots/methodology/data-full-982.png) |

## Perbedaan dan keterbatasan

File implementasi: `pages/executive/methodology.py`,
`src/services/methodology.py`, `src/ui/executive/methodology.py`,
`assets/css/methodology.css`. Navigasi/aktivasi sidebar: `app.py`,
`src/ui/executive/layout.py`, `assets/css/executive.css`. Verifikasi:
`tests/test_methodology.py`, `tests/test_executive_home.py`,
`scripts/check_methodology_visual.py`, `scripts/serve_reference.py`.
Dokumentasi ini, tautan pada kpi_definitions.md, dan rencana
`docs/superpowers/plans/2026-10-26-model-methodology.md` diperbarui.

Inter dan sidebar bersama 256 px dipertahankan, sementara HTML memakai Plus
Jakarta Sans dan sidebar 240 px. Ikon/widget native Streamlit berbeda sedikit.
Pada ruang sempit, header/penjelasan kontrol dapat ditumpuk agar tetap terbaca.
Tabel sumber mempunyai tiga baris untuk membedakan aktif/historis/kamus dengan
benar; tidak mengikuti kekeliruan peran SQLRESULT1 pada contoh. Klaim/fitur/metrik
contoh diganti status bukti yang tersedia; expander sumber bukti ditambahkan.
Tidak ada CSS zoom atau transform scale untuk memaksa kesamaan ukuran.

Halaman informatif dan navigasinya telah diuji; pemilihan model, angka evaluasi,
fitur/preprocessing eksperimen, kalibrasi dan integrasi scoring belum tersedia.
Sumber hasil model yang digunakan: **tidak ada**, karena bukti tersebut tidak
ditemukan di workspace. Sumber materi metodologi adalah dokumen dan layanan
proyek yang disebut di atas. Penyediaan/penelaahan bukti eksperimen dan
pemuatan/publikasi historis produksi tetap pekerjaan terpisah.
