"""Three real stages for active & historical uploads; no ETL/publication work on reruns."""
from datetime import date
from html import escape
import streamlit as st
from src.auth.admin_actions import validate_upload,load_upload,preview_upload,publish_upload
from src.services.admin_upload import (
    MetadataValidationError,format_id_date,format_id_month_year,
    sync_inputs,input_key,validate_stage1_metadata,
)
from src.ui.admin import layout as ui
from src.ui.shared.formatters import number, percent, rupiah
from src.etl.validate_active import ACTIVE_COLUMNS
from src.etl.historical import DATE_FIELDS, comparison_summary
from src.ui.shared.assets import asset_text
from src.ui.shared.paths import ASSETS
from src.ui.shared.header import page_header


def remember_upload():
    file=st.session_state.get('admin_excel')
    draft=st.session_state.setdefault('admin_draft',{})
    draft['upload']=(file.name,file.getvalue()) if file is not None else None


def back(stage):
    st.session_state['admin_workflow']['stage']=stage
    st.session_state['admin_publish_ack']=False
    st.session_state['admin_publish_identical_ack']=False


def sync_export_period_from_date():
    picked=st.session_state.get('admin_export_date')
    if (type(picked) is date
            and st.session_state.get('admin_export_month') is None
            and st.session_state.get('admin_export_year') is None):
        st.session_state['admin_export_month']=picked.month
        st.session_state['admin_export_year']=picked.year


def select_kind(kind):
    draft=st.session_state.setdefault('admin_draft',{})
    if draft.get('dataset_kind','active')!=kind:
        draft['dataset_kind']=kind
        draft['upload']=None
        st.session_state['admin_workflow']=dict(stage=1,dataset_kind=kind)
        st.session_state['admin_stage1_errors']=[]
        st.session_state['admin_warning_ack']=False
        st.session_state['admin_publish_ack']=False
        st.session_state['admin_identical_ack']=False
        st.session_state['admin_publish_identical_ack']=False


def _kind_selector(kind):
    with st.container(key='admin_kind_selector'):
        left,right=st.columns(2,gap='small')
        with left,st.container(key='admin_kind_card_active' if kind!='active' else 'admin_kind_card_active_selected'):
            st.button(
                'Pembiayaan Aktif\n\nContoh ekspor PNM: 1.XLS · Nama file bebas (.xls/.xlsx), kolom privasi dihapus tetap didukung',
                key='admin_kind_active',
                on_click=select_kind,
                args=('active',),
                width='stretch',
                icon=':material/check_circle:' if kind=='active' else ':material/radio_button_unchecked:',
            )
        with right,st.container(key='admin_kind_card_historical' if kind!='historical' else 'admin_kind_card_historical_selected'):
            st.button(
                'Pembiayaan Historis Selesai\n\nContoh ekspor PNM: SQLRESULT.XLS · Nama file bebas (.xls/.xlsx), kolom privasi dihapus tetap didukung',
                key='admin_kind_historical',
                on_click=select_kind,
                args=('historical',),
                width='stretch',
                icon=':material/check_circle:' if kind=='historical' else ':material/radio_button_unchecked:',
            )


def _render_stage1(draft):
    kind=draft.setdefault('dataset_kind','active')
    with st.container(key='admin_metadata'):
        ui.section_heading('1. Informasi Laporan & Metadata','tune')
        _kind_selector(kind)
        if kind=='historical':
            name=st.text_input(
                'Nama Laporan Pengenal *',
                value=draft.get('report_name',''),
                max_chars=255,
                key='admin_report_name',
                placeholder='Contoh: Pembiayaan Historis Selesai 2020–2026',
            )
            scope=st.text_area(
                'Catatan / Cakupan Laporan (opsional)',
                value=draft.get('scope_description',''),
                height=80,
                max_chars=2000,
                key='admin_scope',
                placeholder='Jelaskan cakupan atau catatan ekspor pembiayaan selesai (opsional)',
            )
            values=dict(report_name=name,scope_description=scope)
        else:
            name=st.text_input('Nama Laporan Pengenal *',value=draft.get('report_name',''),max_chars=255,key='admin_report_name',placeholder='Nama laporan pembiayaan aktif')
            export,position=st.columns(2,gap='medium')
            with export,st.container(key='admin_dates_export'):
                st.markdown('**Waktu Ekspor dari Aplikasi**')
                export_unknown=st.checkbox('Waktu ekspor belum diketahui',value=draft.get('export_unknown',True),key='admin_export_unknown')
                month_col,year_col=st.columns(2)
                with month_col:
                    months=[None,*range(1,13)];names=('Januari','Februari','Maret','April','Mei','Juni','Juli','Agustus','September','Oktober','November','Desember')
                    month=st.selectbox('Bulan',months,index=months.index(draft.get('export_month')),placeholder='Pilih bulan',format_func=lambda x:'Pilih bulan' if x is None else names[x-1],disabled=export_unknown,key='admin_export_month')
                with year_col:year=st.number_input('Tahun',min_value=1000,max_value=9999,value=draft.get('export_year'),placeholder='Tahun ekspor',disabled=export_unknown,key='admin_export_year')
                export_date=st.date_input('Tanggal lengkap (opsional)',value=draft.get('export_date'),disabled=export_unknown,format='DD/MM/YYYY',key='admin_export_date',on_change=sync_export_period_from_date)
                today_val=date.today()
                st.caption(f'Maksimal hari ini ({format_id_date(today_val)}). Jika Tanggal lengkap diisi, bulan dan tahunnya wajib sama dengan pilihan Bulan & Tahun di atas.')
                if not export_unknown:
                    live_export_warns=[]
                    if type(export_date) is date and export_date>today_val:
                        live_export_warns.append(f'Tanggal lengkap ekspor ({format_id_date(export_date)}) melebihi hari ini ({format_id_date(today_val)}).')
                    if isinstance(month,int) and isinstance(year,int) and not isinstance(month,bool) and not isinstance(year,bool):
                        if (year,month)>(today_val.year,today_val.month):
                            live_export_warns.append(f'Periode {format_id_month_year(month,year)} melebihi bulan berjalan.')
                        if type(export_date) is date and (export_date.year,export_date.month)!=(year,month):
                            live_export_warns.append(f'Tanggal lengkap ({format_id_date(export_date)}) tidak cocok dengan {format_id_month_year(month,year)}.')
                    if live_export_warns:
                        st.html('<div class="adm-inline-warn" role="alert">'+escape(' '.join(live_export_warns))+'</div>')
            with position,st.container(key='admin_dates_position'):
                st.markdown('**Tanggal Posisi Data Pembiayaan**')
                unknown=st.checkbox('Tanggal posisi belum dikonfirmasi / belum diketahui',value=draft.get('position_unknown',True),key='admin_position_unknown')
                position_date=st.date_input('Tanggal Posisi',value=draft.get('position_date'),disabled=unknown,format='DD/MM/YYYY',key='admin_position_date')
                today_val=date.today()
                st.caption(f'Tanggal kondisi saldo dan kolektibilitas (maksimal hari ini {format_id_date(today_val)}, tidak lebih maju dari Waktu Ekspor). Isi hanya berdasarkan konfirmasi sumber.')
                if not unknown and type(position_date) is date:
                    live_pos_warns=[]
                    if position_date>today_val:
                        live_pos_warns.append(f'Tanggal Posisi ({format_id_date(position_date)}) melebihi hari ini ({format_id_date(today_val)}).')
                    elif not export_unknown:
                        if type(export_date) is date and position_date>export_date:
                            live_pos_warns.append(f'Tanggal Posisi ({format_id_date(position_date)}) lebih maju daripada Waktu Ekspor ({format_id_date(export_date)}).')
                        elif export_date is None and isinstance(month,int) and isinstance(year,int) and (position_date.year,position_date.month)>(year,month):
                            live_pos_warns.append(f'Tanggal Posisi ({format_id_date(position_date)}) lebih maju daripada periode ekspor ({format_id_month_year(month,year)}).')
                    if live_pos_warns:
                        st.html('<div class="adm-inline-warn" role="alert">'+escape(' '.join(live_pos_warns))+'</div>')
            scope=st.text_area('Cakupan Laporan *',value=draft.get('scope_description',''),height=80,max_chars=2000,key='admin_scope',placeholder='Jelaskan cakupan laporan yang benar-benar diketahui')
            values=dict(report_name=name,scope_description=scope,export_unknown=export_unknown,export_month=month,export_year=year,
                        export_date=export_date,position_unknown=unknown,position_date=position_date)
    draft.update(values)
    with st.container(key='admin_files'):
        ui.section_heading('2. Berkas File Excel','upload',badge='Format .xlsx / .xls')
        if kind=='historical':
            st.caption('Unggah berkas Excel pembiayaan selesai (.xls / .xlsx). Nama file bebas (contoh ekspor PNM: SQLRESULT.XLS); kolom non-analitik/privasi yang dihapus tetap didukung. Sistem membaca sheet SQLRESULT atau sheet pertama dengan 3 kolom tanggal wajib (tgl_realisasi, tgl_jatuh_tempo, tgl_akhir_trans). Maksimal 50 MB.')
        else:
            st.caption('Unggah berkas Excel pembiayaan aktif (.xls / .xlsx). Nama file bebas (contoh ekspor PNM: 1.XLS); kolom non-analitik/privasi yang dihapus tetap didukung. Sistem membaca sheet SQLRESULT atau satu-satunya sheet dengan 9 kolom wajib aktif; kamus referensi (contoh: SQLRESULT1.XLS) otomatis fallback ke database bila tidak ada. Maksimal 50 MB.')
        file=st.file_uploader('Pilih File Excel',type=['xls','xlsx'],max_upload_size=50,key='admin_excel',on_change=remember_upload)
        upload=draft.get('upload')
        if file is not None:
            upload=(file.name,file.getvalue());draft['upload']=upload
        if upload:
            st.html('<div class="adm-note">'+ui.icon('file')+' '+escape(upload[0])+' · '+number(len(upload[1])/1024,1)+' KB</div>')
        fp_values={k:str(v) if v is not None else None for k,v in values.items()}
        fp_values['_dataset_kind']=kind
        sync_inputs(st.session_state,input_key(upload[0] if upload else '',upload[1] if upload else b'',fp_values))
        stage1_errors=st.session_state.get('admin_stage1_errors') or []
        if stage1_errors:
            with st.container(key='admin_stage1_error_box'):
                for message in stage1_errors:
                    st.error(message)
        if not upload:
            ui.action_hint('Pilih berkas Excel (.xls atau .xlsx) terlebih dahulu untuk mengaktifkan tombol pemeriksaan.',tone='muted')
        with st.container(horizontal=True,horizontal_alignment='right'):
            if st.button('Baca & Periksa File',type='primary',icon=':material/arrow_forward:',disabled=not upload,key='admin_validate'):
                try:
                    validate_stage1_metadata(values,dataset_kind=kind)
                except MetadataValidationError as error:
                    st.session_state['admin_stage1_errors']=[item['message'] for item in error.errors]
                    st.rerun()
                else:
                    st.session_state['admin_stage1_errors']=[]
                    with st.spinner('Membaca struktur dan memvalidasi sumber…'):ui.call(validate_upload,upload[0],upload[1],values,dataset_kind=kind)
                    st.rerun()
    if kind=='historical':
        ui.note('Data historis selesai dipublikasikan terpisah dari pembiayaan aktif. Seluruh baris sumber dipertahankan tanpa penghapusan otomatis; halaman Evaluasi Pembiayaan Selesai diperbarui setelah penerbitan.')
    else:
        ui.note('Tanggal posisi yang belum diketahui membatasi tren dan indikator tanggal. Dashboard diperbarui setelah penerbitan.')


def _render_stage2_active(flow,draft):
    candidate=flow.get('candidate');findings=flow.get('findings',[])
    with st.container(key='admin_file_summary'):
        ui.section_heading(draft.get('upload',('Berkas Excel',))[0])
        if candidate:ui.file_summary(candidate)
        if st.button('Ubah file atau metadata',icon=':material/arrow_back:',key='admin_edit'):
            back(1);st.rerun()
    blocking=sum(f.severity=='blocking' for f in findings);warnings=sum(f.severity=='warning' for f in findings)
    with st.container(key='admin_totals'):
        st.html('<div class="adm-stats"><div><small>Baris tervalidasi</small><strong>'+number(candidate.summary['rows'] if candidate else None)+'</strong></div><div class="'+('blocking' if blocking else 'good')+'"><small>Masalah penghambat</small><strong>'+number(blocking)+'</strong></div><div class="warning"><small>Catatan / warning</small><strong>'+number(warnings)+'</strong></div></div>')
        if candidate:st.caption(f"Rekening unik: {number(candidate.summary['unique_accounts'])}. Nominal awal: {rupiah(candidate.summary['totals']['jml_pinjaman'])}; outstanding: {rupiah(candidate.summary['totals']['saldo_nominatif'])}; tunggakan pokok: {rupiah(candidate.summary['totals']['tunggakan_pokok'])}.")
    with st.container(key='admin_checks'):
        results,preview=st.tabs(['Hasil Pemeriksaan','Pratinjau Data'],key='admin_checks_tab',on_change='rerun')
        if results.open:
            ui.findings_table(findings,validated=candidate is not None and blocking==0)
            st.caption('Validasi otomatis tidak menggantikan konfirmasi kebenaran data sumber oleh BMT.')
        if preview.open:
            if candidate:ui.preview_table(candidate)
            else:st.info('Pratinjau belum tersedia karena pemeriksaan wajib belum lolos.')
        if warnings and blocking==0:
            ui.note('Warning tetap disimpan bersama lineage. Tanggal atau atribut anomali tidak menghapus nominal kontrak valid; fungsi yang terdampak dibatasi.')
            st.checkbox('Saya telah meninjau warning dan memahami batas penggunaan data.',key='admin_warning_ack')
    col_mapping=flow.get('column_mapping') or (candidate.column_mapping if candidate else None)
    with st.expander('Pemetaan Kolom & Verifikasi Field Sistem',expanded=bool((col_mapping or {}).get('missing_required')),icon=':material/tune:',key='admin_mapping',on_change='rerun') as mapping:
        if mapping.open:
            ui.column_mapping_table(col_mapping,dataset_kind='active')
            st.caption('Marketing/sektor dipetakan melalui kode_group1/2 dari sheet kamus SQLRESULT1, berkas kamus terkonfigurasi, atau fallback kamus tersimpan di database.')
    load_disabled=not candidate or blocking>0 or (warnings>0 and not st.session_state.get('admin_warning_ack'))
    if 'loaded' not in flow and load_disabled:
        if blocking>0 or not candidate:
            ui.action_hint(f'Tombol Muat Kandidat nonaktif: perbaiki {number(blocking)} masalah penghambat pada berkas/metadata lalu periksa ulang.',tone='blocking')
        elif warnings>0 and not st.session_state.get('admin_warning_ack'):
            ui.action_hint('Tombol Muat Kandidat nonaktif: centang kotak persetujuan peninjauan warning di atas untuk melanjutkan.')
    with st.container(key='admin_action_bar'):
        back_col,next_col=st.columns([1,2],vertical_alignment='center')
        with back_col:
            if st.button('Kembali ke Tahap 1',icon=':material/arrow_back:',key='admin_back_upload'):
                back(1);st.rerun()
        with next_col,st.container(horizontal=True,horizontal_alignment='right'):
            if 'loaded' not in flow:
                if st.button('Muat Kandidat',type='primary',disabled=load_disabled,key='admin_load'):
                    with st.spinner('Memuat kandidat dan merekonsiliasi dalam satu transaksi…'):ui.call(load_upload,warnings_acknowledged=st.session_state.get('admin_warning_ack',False))
                    st.rerun()
            else:
                st.success(f"Kandidat #{flow['loaded'].dataset_version_id} · {flow['loaded'].status}. Rekonsiliasi lulus; belum diterbitkan oleh tindakan ini.")
                if st.button('Lanjut ke Konfirmasi',type='primary',icon=':material/arrow_forward:',key='admin_preview'):
                    with st.spinner('Memeriksa preview publikasi…'):ui.call(preview_upload)
                    st.rerun()


def _render_stage2_historical(flow,draft):
    candidate=flow.get('candidate');findings=flow.get('findings',[])
    with st.container(key='admin_file_summary'):
        ui.section_heading(draft.get('upload',('Berkas Historis Excel',))[0])
        if candidate:ui.historical_file_summary(candidate)
        if st.button('Ubah file atau metadata',icon=':material/arrow_back:',key='admin_edit'):
            back(1);st.rerun()
    blocking=sum(f.severity=='blocking' for f in findings);warnings=sum(f.severity=='warning' for f in findings)
    comp=comparison_summary(candidate.rows) if candidate else None
    audit=candidate.audit if candidate else None
    with st.container(key='admin_totals'):
        if comp:
            eligible_cls='blocking' if comp['eligible']==0 else 'good'
            on_time_sub=percent(comp['on_time_percent']) if comp['on_time_percent'] is not None else '—'
            late_sub=percent(comp['late_percent']) if comp['late_percent'] is not None else '—'
            st.html(
                '<div class="adm-stats adm-stats-4">'
                f'<div><small>Total catatan</small><strong>{number(comp["rows"])}</strong></div>'
                f'<div class="{eligible_cls}"><small>Layak dianalisis</small><strong>{number(comp["eligible"])}</strong></div>'
                f'<div class="good"><small>Tepat waktu ({escape(on_time_sub)})</small><strong>{number(comp["on_time"])}</strong></div>'
                f'<div class="warning"><small>Terlambat ({escape(late_sub)})</small><strong>{number(comp["late"])}</strong></div>'
                '</div>'
            )
            st.caption(
                f"Dikecualikan (tanggal tidak layak): {number(comp['excluded_dates'])} · "
                f"Nominal awal tercatat: {rupiah(comp['original_principal'])} · "
                f"Penghambat: {number(blocking)} · Warning: {number(warnings)}."
            )
        else:
            st.html(
                '<div class="adm-stats">'
                '<div><small>Total catatan</small><strong>—</strong></div>'
                f'<div class="blocking"><small>Masalah penghambat</small><strong>{number(blocking)}</strong></div>'
                f'<div class="warning"><small>Catatan / warning</small><strong>{number(warnings)}</strong></div>'
                '</div>'
            )
    with st.container(key='admin_checks'):
        results,preview=st.tabs(['Hasil Pemeriksaan','Pratinjau Data'],key='admin_checks_tab',on_change='rerun')
        if results.open:
            ui.findings_table(findings,validated=candidate is not None and blocking==0,dataset_kind='historical')
            st.caption('Keterlambatan dihitung dari catatan bertanggal valid (selesai setelah jatuh tempo awal). Baris sumber tidak dihapus otomatis.')
        if preview.open:
            if candidate and candidate.rows:ui.historical_preview_table(candidate)
            else:st.info('Pratinjau belum tersedia karena berkas tidak memuat baris data valid.')
        if audit and audit['duplicate_groups'] and audit['identical_rows_decision'] is None and blocking==0:
            sens=audit.get('sensitivity_distinct_rows')
            sens_text=''
            if sens and comp and comp['eligible'] and sens['eligible']:
                sens_text=(
                    f" Perbandingan sensitivitas: seluruh catatan ({number(comp['eligible'])} layak, terlambat {percent(comp['late_percent'])}) "
                    f"vs. baris unik ({number(sens['eligible'])} layak, terlambat {percent(sens['late_percent'])})."
                )
            with st.container(key='admin_identical_box'):
                ui.note(
                    f"Ditemukan {number(audit['duplicate_group_count'])} kelompok baris identik "
                    f"({number(audit['identical_records'])} baris, termasuk {number(audit['duplicate_extra_records'])} baris ekstra). "
                    f"Seluruh baris tetap dipertahankan tanpa penghapusan otomatis.{sens_text}"
                )
                st.checkbox(
                    'Baris identik pada berkas ini telah dikonfirmasi BMT sebagai catatan pembiayaan terpisah (pertahankan seluruh catatan).',
                    key='admin_identical_ack',
                )
                st.text_input(
                    'Catatan konfirmasi BMT (opsional)',
                    key='admin_identical_note',
                    max_chars=250,
                    placeholder='Contoh: Konfirmasi lisan/tertulis pengurus BMT bahwa transaksi berbeda dengan nilai sama',
                    disabled=not st.session_state.get('admin_identical_ack'),
                )
        elif audit and audit['duplicate_groups'] and audit['identical_rows_decision'] is not None:
            st.info(
                f"Baris identik ({number(audit['duplicate_group_count'])} kelompok · {number(audit['identical_records'])} baris) "
                f"telah tercatat sebagai catatan terpisah ({audit['identical_rows_decision'].get('decision_id')})."
            )
        if warnings and blocking==0:
            ui.note('Warning tanggal/nominal tetap disimpan pada lineage. Catatan bertanggal tidak valid dikecualikan otomatis dari rasio keterlambatan.')
            st.checkbox('Saya telah meninjau warning dan memahami batas penggunaan data historis.',key='admin_warning_ack')
    col_mapping=flow.get('column_mapping') or (candidate.column_mapping if candidate else None)
    with st.expander('Pemetaan Kolom & Verifikasi Field Sistem',expanded=bool((col_mapping or {}).get('missing_required')),icon=':material/tune:',key='admin_mapping',on_change='rerun') as mapping:
        if mapping.open:
            ui.column_mapping_table(col_mapping,dataset_kind='historical')
            st.caption('Data historis selesai tidak digabungkan ke pembiayaan aktif dan tidak memiliki kolom no_rekening. Kolom non-analitik/privasi diabaikan tanpa error.')
    load_disabled=not candidate or blocking>0 or (warnings>0 and not st.session_state.get('admin_warning_ack'))
    if 'loaded' not in flow and load_disabled:
        if blocking>0 or not candidate:
            ui.action_hint(f'Tombol Muat Kandidat nonaktif: perbaiki {number(blocking)} masalah penghambat pada berkas historis lalu periksa ulang.',tone='blocking')
        elif warnings>0 and not st.session_state.get('admin_warning_ack'):
            ui.action_hint('Tombol Muat Kandidat nonaktif: centang kotak persetujuan peninjauan warning historis di atas untuk melanjutkan.')
    with st.container(key='admin_action_bar'):
        back_col,next_col=st.columns([1,2],vertical_alignment='center')
        with back_col:
            if st.button('Kembali ke Tahap 1',icon=':material/arrow_back:',key='admin_back_upload'):
                back(1);st.rerun()
        with next_col,st.container(horizontal=True,horizontal_alignment='right'):
            if 'loaded' not in flow:
                if st.button('Muat Kandidat',type='primary',disabled=load_disabled,key='admin_load'):
                    with st.spinner('Memuat kandidat historis dan memverifikasi manifest dalam satu transaksi…'):
                        ui.call(
                            load_upload,
                            warnings_acknowledged=st.session_state.get('admin_warning_ack',False),
                            identical_rows_confirmed=st.session_state.get('admin_identical_ack',False),
                            identical_rows_note=st.session_state.get('admin_identical_note'),
                        )
                    st.rerun()
            else:
                st.success(f"Kandidat historis #{flow['loaded']['dataset_version_id']} · {flow['loaded']['status']}. Rekonsiliasi & manifest lulus; belum diterbitkan oleh tindakan ini.")
                if st.button('Lanjut ke Konfirmasi',type='primary',icon=':material/arrow_forward:',key='admin_preview'):
                    with st.spinner('Memeriksa preview publikasi historis…'):ui.call(preview_upload)
                    st.rerun()


def _render_stage3_active(flow):
    candidate=flow['candidate'];preview=flow['preview']
    st.html('<div><h2 style="margin:0;font-size:20px">Konfirmasi Data untuk Dashboard</h2></div>')
    if flow.get('published'):
        published=flow['published'];st.success(f"Publikasi #{published['publication_id']} tercatat. "+('Menjadi sumber aktif dashboard.' if published['is_current'] else 'Bukan sumber aktif saat ini; tidak diaktifkan ulang.'))
    with st.container(key='admin_report'):
        ui.section_heading('Ringkasan Laporan','file','Rincian identitas berkas dan kandidat yang akan diaktifkan')
        ui.file_summary(candidate)
        st.caption(f"Kandidat #{preview['candidate']['dataset_version_id']} · status {preview['candidate']['status']} · kamus #{preview['reference']['dataset_version_id'] if preview['reference'] else '—'}")
        if st.button('Ubah',icon=':material/edit:',key='admin_change_report'):
            back(1);st.rerun()
    with st.container(key='admin_publish_checks'):
        ui.section_heading('Ringkasan Hasil Pemeriksaan','check')
        st.write(f"{len(preview['blockers'])} masalah penghambat · {len(preview['warnings'])} warning tersimpan.")
        reconciliation=preview.get('reconciliation')
        if reconciliation:
            st.caption('Rekonsiliasi sumber–database lulus: '+number(reconciliation['rows'])+' baris; '+number(reconciliation['unique_accounts'])+' rekening unik. Outstanding '+rupiah(reconciliation['totals']['saldo_nominatif'])+'; tunggakan pokok '+rupiah(reconciliation['totals']['tunggakan_pokok'])+'.')
        if candidate.position_date is None:ui.note('Tanggal posisi belum diketahui. BI statis tersedia; tren posisi dan perhitungan yang memerlukan tanggal posisi belum tersedia.')
        for blocker in preview['blockers']:st.error(blocker['message'])
        with st.expander('Warning dan dampak penggunaan',key='admin_publish_warnings',on_change='rerun') as warnings_detail:
            if warnings_detail.open:
                ui.findings_table([f for f in candidate.findings if f.severity=='warning'])
        if st.button('Lihat hasil pemeriksaan',key='admin_return_checks'):
            back(2);st.rerun()
    with st.container(key='admin_publish_impact'):
        ui.section_heading('Sumber Data Dashboard','sync','Perbandingan sumber sebelum dan sesudah penerbitan')
        previous=preview['previous_publication'];before=f"Publikasi #{previous['publication_id']} · dataset #{previous['dataset_version_id']}" if previous else 'Belum ada publikasi aktif'
        st.html('<div class="adm-comparison"><article><small>Sumber saat ini (saat preview)</small><strong>'+escape(before)+'</strong><p>Tetap aktif apabila penerbitan dibatalkan atau gagal.</p></article><article><small>Sumber setelah penerbitan</small><strong>'+escape(candidate.report_metadata['report_name'])+'</strong><p>'+number(candidate.summary['rows'])+' kontrak · '+escape(candidate.active_source.path.name)+'</p></article></div>')
        st.caption('Penerbitan mengganti sumber pembiayaan aktif yang digunakan dashboard.')
        if st.button('Perbarui preview',icon=':material/refresh:',key='admin_refresh_preview'):
            with st.spinner('Memeriksa ulang syarat publikasi…'):ui.call(preview_upload)
            st.rerun()
    if not flow.get('published'):
        st.checkbox('Saya mengonfirmasi kandidat dan dampak publikasi di atas.',key='admin_publish_ack',disabled=not preview['can_publish'])
        publish_disabled=not preview['can_publish'] or not st.session_state.get('admin_publish_ack')
        if publish_disabled:
            if not preview['can_publish']:
                ui.action_hint('Tombol Terbitkan nonaktif: selesaikan masalah penghambat pada ringkasan pemeriksaan terlebih dahulu.',tone='blocking')
            else:
                ui.action_hint('Tombol Terbitkan nonaktif: centang kotak konfirmasi kandidat dan dampak publikasi di atas untuk mengaktifkan.')
        with st.container(key='admin_action_bar'):
            left,right=st.columns([1,1],vertical_alignment='center')
            with left:
                if st.button('Kembali ke Pemeriksaan',icon=':material/arrow_back:',key='admin_back_checks'):
                    back(2);st.rerun()
            with right,st.container(horizontal=True,horizontal_alignment='right'):
                if st.button('Terbitkan ke Dashboard',type='primary',icon=':material/publish:',disabled=publish_disabled,key='admin_publish'):
                    with st.spinner('Menerbitkan kandidat secara atomik…'):ui.call(publish_upload,confirmed=st.session_state.get('admin_publish_ack',False))
                    st.rerun()


def _render_stage3_historical(flow):
    candidate=flow['candidate'];preview=flow['preview']
    comp=comparison_summary(candidate.rows)
    st.html('<div><h2 style="margin:0;font-size:20px">Konfirmasi Data Historis untuk Dashboard</h2></div>')
    if flow.get('published'):
        published=flow['published']
        st.success(
            f"Publikasi historis #{published['publication_id']} tercatat. "
            + ('Menjadi sumber aktif halaman Evaluasi Pembiayaan Selesai.' if published.get('is_current') else 'Sudah pernah diterbitkan sebelumnya; penunjuk saat ini tidak diubah.')
        )
    with st.container(key='admin_report'):
        ui.section_heading('Ringkasan Laporan Historis','file','Rincian berkas dan kandidat pembiayaan selesai yang akan diterbitkan')
        ui.historical_file_summary(candidate)
        st.caption(f"Kandidat #{preview['dataset_version_id']} · status {preview['status']} · rekonsiliasi {preview['reconciliation']}")
        if st.button('Ubah',icon=':material/edit:',key='admin_change_report'):
            back(1);st.rerun()
    with st.container(key='admin_publish_checks'):
        ui.section_heading('Ringkasan Hasil Pemeriksaan & Rekonsiliasi','check')
        st.write(f"Rekonsiliasi sumber–database lulus · {number(preview['warnings'])} catatan/warning tersimpan.")
        on_pct=percent(comp['on_time_percent']) if comp['on_time_percent'] is not None else '—'
        late_pct=percent(comp['late_percent']) if comp['late_percent'] is not None else '—'
        st.caption(
            f"Total catatan: {number(comp['rows'])} · Layak dianalisis: {number(comp['eligible'])} · "
            f"Tepat waktu: {number(comp['on_time'])} ({on_pct}) · Terlambat: {number(comp['late'])} ({late_pct}) · "
            f"Nominal awal: {rupiah(comp['original_principal'])}."
        )
        audit=preview['audit']
        if audit['duplicate_groups'] and audit['identical_rows_decision'] is not None:
            st.info(
                f"Keputusan baris identik tercatat ({audit['identical_rows_decision'].get('decision_id')}): "
                f"{number(audit['duplicate_group_count'])} kelompok baris identik dipertahankan seluruhnya."
            )
        with st.expander('Warning dan dampak penggunaan',key='admin_publish_warnings',on_change='rerun') as warnings_detail:
            if warnings_detail.open:
                ui.findings_table([f for f in flow.get('findings',[]) if f.severity=='warning'],dataset_kind='historical')
        if st.button('Lihat hasil pemeriksaan',key='admin_return_checks'):
            back(2);st.rerun()
    with st.container(key='admin_publish_impact'):
        ui.section_heading('Sumber Data Dashboard Historis','sync','Perbandingan publikasi historis sebelum dan sesudah penerbitan')
        previous=preview.get('previous_publication')
        before=(
            f"Publikasi #{previous['publication_id']} · {previous['report_name'] or 'Dataset #' + str(previous['dataset_version_id'])}"
            if previous else 'Belum ada publikasi historis aktif'
        )
        target_name=(candidate.report_metadata or {}).get('report_name') or preview.get('report_name') or 'Pembiayaan Historis Selesai'
        st.html(
            '<div class="adm-comparison">'
            f'<article><small>Sumber historis saat ini (saat preview)</small><strong>{escape(before)}</strong><p>Tetap aktif apabila penerbitan dibatalkan atau gagal.</p></article>'
            f'<article><small>Sumber historis setelah penerbitan</small><strong>{escape(target_name)}</strong><p>{number(comp["rows"])} catatan ({number(comp["eligible"])} layak) · {escape(candidate.source.path.name)}</p></article>'
            '</div>'
        )
        st.caption('Penerbitan mengganti sumber data pada halaman Evaluasi Pembiayaan Selesai. Data pembiayaan aktif tidak terpengaruh.')
        if st.button('Perbarui preview',icon=':material/refresh:',key='admin_refresh_preview'):
            with st.spinner('Memeriksa ulang syarat publikasi historis…'):ui.call(preview_upload)
            st.rerun()
    if not flow.get('published'):
        needs_identical=bool(preview.get('needs_identical_confirmation'))
        if needs_identical:
            with st.container(key='admin_publish_identical_box'):
                ui.note(
                    f"Kandidat ini memiliki {number(audit['duplicate_group_count'])} kelompok baris identik "
                    f"({number(audit['duplicate_extra_records'])} baris ekstra) yang belum dikonfirmasi di Tahap 2. "
                    "Centang konfirmasi BMT di bawah ini apabila baris identik telah diverifikasi sebagai catatan terpisah."
                )
                st.checkbox(
                    'Saya mengonfirmasi baris identik pada berkas ini telah diverifikasi BMT sebagai catatan pembiayaan terpisah.',
                    key='admin_publish_identical_ack',
                )
                st.text_input(
                    'Catatan konfirmasi BMT saat publikasi (opsional)',
                    key='admin_publish_identical_note',
                    max_chars=250,
                    placeholder='Contoh: Konfirmasi BMT untuk publikasi historis ini',
                    disabled=not st.session_state.get('admin_publish_identical_ack'),
                )
        identical_ready=(not needs_identical) or bool(st.session_state.get('admin_publish_identical_ack'))
        can_enable=bool(preview.get('can_publish') or (needs_identical and identical_ready))
        st.checkbox('Saya mengonfirmasi kandidat historis dan dampak publikasi di atas.',key='admin_publish_ack',disabled=not can_enable)
        publish_disabled=not can_enable or not st.session_state.get('admin_publish_ack')
        if publish_disabled:
            if needs_identical and not identical_ready:
                ui.action_hint('Tombol Terbitkan nonaktif: centang konfirmasi baris identik BMT dan kotak konfirmasi publikasi di atas.')
            else:
                ui.action_hint('Tombol Terbitkan nonaktif: centang kotak konfirmasi kandidat historis di atas untuk mengaktifkan penerbitan.')
        with st.container(key='admin_action_bar'):
            left,right=st.columns([1,1],vertical_alignment='center')
            with left:
                if st.button('Kembali ke Pemeriksaan',icon=':material/arrow_back:',key='admin_back_checks'):
                    back(2);st.rerun()
            with right,st.container(horizontal=True,horizontal_alignment='right'):
                if st.button('Terbitkan ke Dashboard',type='primary',icon=':material/publish:',disabled=publish_disabled,key='admin_publish'):
                    with st.spinner('Menerbitkan kandidat historis secara atomik…'):
                        ui.call(
                            publish_upload,
                            confirmed=st.session_state.get('admin_publish_ack',False),
                            identical_rows_confirmed=bool(st.session_state.get('admin_publish_identical_ack',False)),
                            identical_rows_note=st.session_state.get('admin_publish_identical_note'),
                        )
                    st.rerun()


def render():
    flow=st.session_state.setdefault("admin_workflow",dict(stage=1))
    draft=st.session_state.setdefault("admin_draft",{})
    with st.container(key='admin_page'), st.container(key='admin_upload_redesign'):
        st.html('<style>'+asset_text(ASSETS/'css/admin_modern_shell.css')+asset_text(ASSETS/'css/admin_upload_redesign.css')+'</style>')
        page_header('Unggah & Validasi Data')
        ui.stepper(flow['stage'])
        kind=flow.get('dataset_kind') or draft.get('dataset_kind','active')
        if flow['stage']==1:
            _render_stage1(draft)
        elif flow['stage']==2:
            if kind=='historical':_render_stage2_historical(flow,draft)
            else:_render_stage2_active(flow,draft)
        else:
            if kind=='historical':_render_stage3_historical(flow)
            else:_render_stage3_active(flow)
        ui.footer()
