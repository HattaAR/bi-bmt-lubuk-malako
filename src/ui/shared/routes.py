"""Public URL catalogue; anonymous aliases render login, never protected pages."""
ROUTES={
 'admin': [('admin/upload.py','Unggah & validasi','admin-validasi'),('admin/history.py','Riwayat unggahan','admin-riwayat')],
 'executive': [('executive/home.py','Beranda','pimpinan'),('executive/quality.py','Kualitas Portofolio','kualitas-portofolio'),
 ('executive/monitoring.py','Pemantauan & Prioritas','pemantauan'),('executive/concentration.py','Konsentrasi Portofolio','konsentrasi'),
 ('executive/marketing.py','Portofolio Marketing','portofolio-marketing'),('executive/historical.py','Analisis Historis','analisis-historis'),
 ('executive/simulation.py','Simulasi Jadwal','simulasi-jadwal'),('executive/history_trends.py','Riwayat & Tren','riwayat-tren'),
 ('executive/methodology.py','Model & Metodologi','model-metodologi')]
}
