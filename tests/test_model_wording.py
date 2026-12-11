"""Presentation semantics; synthetic results only, no model/DB access."""
import unittest
from unittest.mock import MagicMock,patch


class ModelWordingTests(unittest.TestCase):
    def render_model(self,status,score):
        from src.ui.executive import model_analysis as ui
        model=dict(status=status,class_1_score=score,out_of_range_features=[],
            reasons=[] if status=='scored' else ['model_input_status:ineligible'],
            limitations=['maturity_revision_history_unknown'],dataset_id=9001,
            model_version='synthetic',preprocessing_version='synthetic',policy_version='synthetic')
        outcome=dict(status='available',publication_id=10,financing_code='PB-009001-000001',model=model)
        with patch.object(ui,'st') as st,patch.object(ui,'page_guard') as guard,\
                patch.object(ui,'protected_action',return_value=outcome):
            ui.render(dict(detail={'financing_code':outcome['financing_code']},publication={'publication_id':10}))
            guard.assert_called_once_with('executive')
            return st

    def test_score_explains_target_without_claiming_class_or_calibrated_probability(self):
        st=self.render_model('scored',.456789)
        self.assertEqual(st.metric.call_args.args,('Skor model untuk keterlambatan penyelesaian','0,456789'))
        text=' '.join(str(c.args[0]) for c in st.caption.call_args_list)
        for phrase in ('Skor 0–1','setelah jatuh tempo awal','bukan label kelas',
                       'persentase peluang terlambat yang sudah tervalidasi',
                       'tidak menentukan status Lancar/Macet','daftar Perlu Ditinjau',
                       'Riwayat revisi jatuh tempo belum diketahui'):
            self.assertIn(phrase,text)
        self.assertEqual(text.lower().count('belum dikalibrasi'),1)
        self.assertNotIn('Target penelitian: kelas 1',text)

    def test_abstention_and_model_failure_remain_dash_with_reason(self):
        for status in ('invalid_input','out_of_training_range','revised_maturity_unverified','model_unavailable'):
            with self.subTest(status=status):
                st=self.render_model(status,None)
                self.assertEqual(st.metric.call_args.args[1],'—')
                self.assertTrue(st.info.call_args.args[0])

    def test_a_real_zero_score_is_still_a_decimal(self):
        st=self.render_model('scored',0.)
        self.assertEqual(st.metric.call_args.args[1],'0,000000')

    def test_monitoring_basis_explains_lancar_and_overlap(self):
        from src.ui.executive import monitoring as ui
        with patch.object(ui,'st') as st,patch.object(ui,'dimension_filter'):
            st.columns.side_effect=lambda ratios,**kwargs:[MagicMock() for _ in ratios]
            st.session_state={'monitor_maturity_status':None}
            ui.render_scopes()
            ui.controls({'marketing':[],'sectors':[],'collectibility':[]},publication=None)
        text=' '.join(str(c.args[0]) for c in st.write.call_args_list)
        for phrase in ('tunggakan pokok positif atau kolektibilitas Kurang Lancar, Diragukan, atau Macet',
                       'Kontrak Lancar dengan tunggakan juga masuk',
                       'Tunggakan sebagian'):
            self.assertIn(phrase,text)
        self.assertNotIn('Tunggakan parsial',text)
        caption=' '.join(str(c.args[0]) for c in st.caption.call_args_list)
        self.assertIn('jangan menjumlahkan',caption)

    def test_methodology_and_download_define_classes_separately_from_collectibility(self):
        from src.ui.executive.methodology import feature_html,metadata_html
        from src.services.methodology import public_documentation
        evidence=dict(status='verified',scoring_enabled=True)
        for text in (feature_html(evidence),public_documentation()):
            self.assertIn('kelas 1 = penyelesaian setelah jatuh tempo awal',text)
            self.assertIn('kelas 0 = penyelesaian sebelum atau tepat jatuh tempo awal',text)
            self.assertIn('keterlambatan angsuran bulanan',text)
        self.assertIn('Skor model untuk keterlambatan penyelesaian',metadata_html(evidence))


if __name__=='__main__':unittest.main()
