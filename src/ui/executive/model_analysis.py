"""On-demand model result in the existing guarded detail dialog."""
import streamlit as st
from src.auth.ui import page_guard,protected_action
from src.auth.actions import analyze_monitoring_model
from src.ui.shared.formatters import number

STATUS_TEXT={
    'invalid_input':'Input model tidak layak: ada nilai kosong, tanggal ambigu/anomali, atau pembagi/tipe yang tidak valid.',
    'out_of_training_range':'Fitur berada di luar rentang training. Skor tidak diberikan; data tidak dikoreksi atau dipotong.',
    'revised_maturity_unverified':'Jatuh tempo diketahui telah direvisi, tetapi tanggal awal belum terverifikasi. Skor tidak diberikan.',
    'model_unavailable':'Model sementara tidak tersedia. Informasi pembiayaan dan layanan BI tetap dapat digunakan.',
}
FIELD_TEXT={'bi_jangka_waktu':'tenor','jml_pinjaman':'nominal awal','bi_margin':'margin',
    'durasi_kontrak_hari':'durasi kontrak','nilai_pinjaman_per_hari_kontrak':'nominal per hari kontrak',
    'hari_per_unit_tenor':'hari per unit tenor','tgl_realisasi':'tanggal realisasi',
    'tgl_jatuh_tempo':'tanggal jatuh tempo','model_input_status':'status kelayakan dari validasi'}
REASON_TEXT={'missing':'belum tersedia','ambiguous_date':'tanggal ambigu','nonpositive_duration':'durasi tidak positif',
    'ineligible':'tidak layak menurut validasi','must_be_positive':'harus positif','nonfinite':'angka tidak finite',
    'fractional_int64':'pecahan tidak sesuai tipe fitur','negative':'nilai negatif','invalid_date':'tanggal tidak valid'}


def render(result):
    page_guard('executive')
    row=result.get('detail')
    if not row:return
    with st.container(key='model_analysis',border=True):
        st.subheader('Analisis Model')
        outcome=protected_action(analyze_monitoring_model,detail_code=row['financing_code'],
                                 expected_publication_id=result['publication']['publication_id'])
        if outcome['status']=='disabled':
            st.caption('Analisis Model belum diaktifkan pada konfigurasi ini.');return
        if outcome['status']=='stale_version':
            st.info('Publikasi atau record berubah. Tutup detail dan pilih ulang dari daftar.');return
        model=outcome['model'];status=model['status']
        st.html('<span data-model-status="'+status+'" aria-hidden="true"></span>')
        score=model['class_1_score']
        st.metric('Skor model untuk keterlambatan penyelesaian',number(score,6) if score is not None else '—')
        st.caption('Skor model belum dikalibrasi. Skor 0–1 menunjukkan kecenderungan model terhadap penyelesaian setelah jatuh tempo awal. Angka ini bukan label kelas atau persentase peluang terlambat yang sudah tervalidasi.')
        st.caption('Skor tidak menentukan status Lancar/Macet maupun alasan pembiayaan masuk daftar Perlu Ditinjau.')
        if status!='scored':
            st.info(STATUS_TEXT.get(status,'Skor tidak tersedia.'))
            fields=model['out_of_range_features'] or [r.split(':',1)[0] for r in model['reasons'] if ':' in r]
            if fields:st.caption('Periksa: '+', '.join(FIELD_TEXT.get(n,n) for n in fields)+'.')
            for reason in model['reasons']:
                if ':' in reason:
                    field,code=reason.split(':',1)
                    st.caption(FIELD_TEXT.get(field,field)+': '+REASON_TEXT.get(code,'tidak sesuai persyaratan fitur')+'.')
        if 'maturity_revision_history_unknown' in model['limitations']:
            st.caption('Riwayat revisi jatuh tempo belum diketahui; tanggal awal belum diverifikasi per record.')
        with st.expander('Cakupan analisis model',key='model_analysis_scope',on_change='rerun'):
            st.caption(f'Kode {outcome["financing_code"]} · Publikasi {outcome["publication_id"]} · Dataset {model["dataset_id"]}')
            st.caption('Model '+model['model_version']+' · Preprocessing '+model['preprocessing_version']+' · Policy '+model['policy_version'])
