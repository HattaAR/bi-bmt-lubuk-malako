"""Public URL catalogue; anonymous aliases render login, never protected pages."""
ROUTES={
 'admin': [('admin/upload.py','Unggah & validasi','admin-validasi'),('admin/history.py','Riwayat unggahan','admin-riwayat'),('admin/users.py','Manajemen pengguna','admin-pengguna')],
 'executive': [('executive/home.py','Ringkasan Portofolio','pimpinan'),
 ('executive/monitoring.py','Pemantauan Pembiayaan','pemantauan'),('executive/maturity.py','Jatuh Tempo Pembiayaan','jatuh-tempo'),('executive/concentration.py','Konsentrasi Portofolio','konsentrasi'),
 ('executive/marketing.py','Portofolio Marketing','portofolio-marketing'),('executive/historical.py','Evaluasi Pembiayaan Selesai','analisis-historis'),
 ('executive/methodology.py','Panduan Membaca Dashboard','model-metodologi')]
}

# Executive aliases stay out of the sidebar. app.py registers the Admin upload bookmark
# from ROUTES as a separate page because the default upload page lives at root.
ALIASES={'executive':[('executive/history_trends.py','Riwayat & Tren','riwayat-tren'),
    ('executive/quality.py','Ringkasan Portofolio (tautan lama)','kualitas-portofolio'),
    ('executive/simulation.py','Simulasi pokok (tautan lama)','simulasi-jadwal')]}
