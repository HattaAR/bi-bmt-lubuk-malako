from decimal import Decimal
import unittest
from unittest.mock import Mock,patch


class PageMotionTests(unittest.TestCase):
    def test_percentage_keeps_exact_final_and_accessible_static_text(self):
        from src.ui.executive.motion import percent_markup
        html=percent_markup(Decimal('4.002842'), '4,00%')
        self.assertIn('data-bmt-count="4.002842"',html)
        self.assertIn('data-bmt-final="4,00%"',html)
        self.assertIn('class="bmt-motion-sr"',html)
        self.assertIn('aria-hidden="true"',html)
        self.assertNotIn('aria-live',html)

    def test_unavailable_percentage_is_not_animated_and_text_is_escaped(self):
        from src.ui.executive.motion import percent_markup
        self.assertEqual(percent_markup(None,'—'),'—')
        html=percent_markup(Decimal('2'),'<value>')
        self.assertNotIn('<value>',html)
        self.assertIn('&lt;value&gt;',html)

    def test_muted_decimals_and_compact_rupiah_markup_keep_accessible_finals(self):
        from src.ui.executive.motion import compact_rupiah_markup, number_markup
        html = number_markup(Decimal('1250000.00'), 'Rp1.250.000,00', prefix='Rp', places=2, muted_decimals=True)
        self.assertIn('data-bmt-dec-muted="1"', html)
        self.assertIn('<span class="bmt-motion-sr">Rp1.250.000,00</span>', html)
        self.assertIn('Rp1.250.000<span class="bmt-kpi-dec">,00</span>', html)
        compact = compact_rupiah_markup(Decimal('1500000'), 'Rp1,50 juta', include_thousands=True)
        self.assertIn('data-bmt-count="1.5', compact)
        self.assertIn('data-bmt-prefix="Rp"', compact)
        self.assertIn('data-bmt-suffix=" juta"', compact)
        self.assertEqual(compact_rupiah_markup(None, '—'), '—')

    def test_scope_changes_with_publication_reference_and_filter(self):
        from src.ui.executive.motion import motion_scope
        base={'publication':{'publication_id':1,'dataset_version_id':2,'reference_dataset_version_id':3},
              'filters':{'marketing_id':None,'sector_id':None}}
        first=motion_scope(base)
        self.assertEqual(first,motion_scope(dict(base,context={'ignored':'private information'})))
        self.assertNotEqual(first,motion_scope(dict(base,filters={'marketing_id':1,'sector_id':None})))
        self.assertNotEqual(first,motion_scope(dict(base,publication=dict(base['publication'],publication_id=2))))
        self.assertNotEqual(first,motion_scope(dict(base,publication=dict(base['publication'],reference_dataset_version_id=4))))
        self.assertNotEqual(motion_scope(dict(base,metric='outstanding')),motion_scope(dict(base,metric='contracts')))
        self.assertNotEqual(motion_scope(dict(base,group_by='sector')),motion_scope(dict(base,group_by='marketing')))

    def test_loading_frame_clears_on_data_or_exception_without_fake_kpis(self):
        from src.ui.executive.page_runtime import loading_frame,finish_loading
        slot=Mock()
        with patch('src.ui.executive.page_runtime.st.empty',return_value=slot),patch('src.ui.executive.page_runtime.st.html'):
            with loading_frame('Kualitas Portofolio'):
                finish_loading({'publication':None,'filters':{}})
            slot.empty.assert_called_once()
            html=slot.html.call_args.args[0]
            self.assertIn('aria-busy="true"',html)
            self.assertNotIn('0,00',html)
            slot.reset_mock()
            with self.assertRaises(ValueError):
                with loading_frame('Beranda'):raise ValueError('read failed')
            slot.empty.assert_called_once()
