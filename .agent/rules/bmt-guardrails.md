ATURAN WAJIB WORKSPACE — BI BMT LUBUK MALAKO
1. Baca `AGENTS.md`, `DESIGN.md`, dan `docs/EXECUTIVE_DECISIONS.md` sebelum merencanakan perubahan.
2. JANGAN mengubah struktur folder, memindahkan/menghapus file lama, mengganti stack (Python + Streamlit + MySQL via Laragon + `st.html()`/SVG), atau menambah dependency baru.
3. JANGAN pernah mengubah database produksi MySQL, data mentah (`data/raw/`), artefak model ML (`models/`), rumus KPI, definisi kolektibilitas, aturan Perlu Ditinjau, isolasi filter lokal, maupun 9 jalur drill-down.
4. Pengujian browser/CDP wajib memakai launcher resmi (`scripts.run_dashboard`) dengan database/skema dan akun sintetis saja, lalu tutup proses uji dan nonaktifkan akun sintetis setelah selesai.
5. DILARANG menjalankan perintah Git yang mengubah riwayat atau kondisi repo (`git commit`, `git push`, `git reset`, `git checkout --`, `git clean`). Seluruh commit dilakukan manual oleh pengguna.
6. Selalu buat perubahan seminimal mungkin sesuai cakupan yang diminta. Jangan menyentuh halaman Login, halaman Admin, atau halaman lain di luar lingkup tugas.