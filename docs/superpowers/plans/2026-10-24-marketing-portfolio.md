# Portofolio Marketing

Implementasi mengikuti permintaan pengguna dan pasangan referensi desain UI
`references/pimpinan/portofolio_marketing_bi_bmt_lubuk_malako/{screen.png,code.html}`.
Tidak ada konsep baru; Inter lokal, sidebar/filter/header bersama dipertahankan.

- [x] Tes agregat marketing/penyebut, kosong/nol/unknown dan snapshot.
- [x] Guard baca memakai get_concentration(group_by='marketing') yang tersedia.
- [x] Halaman, navigasi, ringkasan, dot plot/batang, sorotan dan tabel.
- [x] Drilldown nyata dengan marketing/sektor dan pemeriksaan perubahan publikasi.
- [x] Browser app.py asli + login sintetis: tiga viewport PC dan HTML sebanding.
- [x] Regresi terdampak, kompilasi, fingerprint produksi baca-saja, dokumentasi.

Selesai diverifikasi 25 Oktober 2026. Bukti, pembagian tes sebelumnya/lanjutan,
diagnosis event Enter harness dan dialog refresh dicatat di
`docs/MARKETING_PORTFOLIO.md`. Tidak ada perubahan state/auth untuk menutupi
masalah script browser; fitur belum tersedia dan perbedaan referensi dicatat.

Semua fixture/akun sintetis hanya pada bi_bmt_test_* yang dibuat helper uji.
Tidak membuat target, tren, skor, label evaluasi, tanggal ekspor, atau tautan
metodologi yang belum tersedia. Kontrak menunggak disajikan terpisah dari KL/D/M.
