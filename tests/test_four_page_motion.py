"""Animation presentation must keep final data and the operational page owner."""
import unittest
from decimal import Decimal
from datetime import date
from unittest.mock import patch


class FourPageMotionTests(unittest.TestCase):
    def test_wholly_empty_concentration_explicitly_signals_absent_charts(self):
        from src.services.concentration_groups import summarize
        from src.ui.executive.concentration_analysis import summary_html
        r=dict(publication=dict(publication_id=1),filters={},status='empty_selection',**summarize([]))
        self.assertIn('data-bmt-stage-empty',summary_html(r))
        self.assertNotIn('data-bmt-stage-enter',summary_html(r))
        self.assertEqual(r['totals']['contracts'],0)

    def test_maturity_bars_and_concentration_panel_are_opt_in_and_stably_identified(self):
        from src.services.maturity import summarize as maturity
        from src.ui.executive.maturity import charts_html,kpis_html
        publication=dict(publication_id=1,dataset_version_id=2,position_date=date(2024,3,1),position_date_status='confirmed')
        r=dict(publication=publication,filters={},**maturity([dict(outstanding_principal=Decimal(100),maturity_date=date(2024,3,1),realization_date=date(2020,1,1),collectibility_code='L')],publication))
        self.assertIn('data-bmt-stage',charts_html(r))
        self.assertIn('data-bmt-root-id="maturity-distribution"',charts_html(r))
        self.assertIn('class="mt-column-bar" style="--mt-height:100%"',charts_html(r))
        self.assertIn('data-bmt-stage-col',charts_html(r))
        self.assertIn('data-bmt-stage-card',kpis_html(r))
        self.assertIn('data-bmt-count=',kpis_html(r))
        from src.services.concentration_groups import summarize
        from src.ui.executive.concentration_analysis import ranking_html as concentration, summary_html as concentration_summary
        r=dict(publication=publication,filters={},status='available',**summarize([dict(sector_id=1,sector_name='Fiktif',outstanding_principal=Decimal(100),overdue_principal=Decimal(5))]))
        self.assertIn('data-bmt-stage-card',concentration_summary(r))
        self.assertIn('data-bmt-dec-muted="1"',concentration_summary(r))
        html=concentration(r,'sector')
        self.assertIn('data-bmt-stage-enter',html)
        self.assertIn('data-bmt-root-id="concentration-sector-ranking"',html)
        self.assertIn('data-bmt-root-id="concentration-tenor-ranking"',concentration(r,'tenor'))
        self.assertIn('data-group="1"',html)
        self.assertIn('>100,00% dari total</small>',html)
        self.assertIn('data-bmt-stage-bar',html)
        self.assertNotIn('opacity:0',html)

    def test_summary_retains_accessible_final_values_and_marks_chart_entry(self):
        from tests.test_portfolio_summary import example
        from src.ui.executive.portfolio_summary import charts_html,kpi_html
        r=example()
        html=charts_html(r)
        self.assertIn('data-bmt-stage-enter',html)
        self.assertIn('ps-donut',html)
        self.assertNotIn('data-bmt-stage-bar',html)
        self.assertIn('aria-hidden="true"',kpi_html(r))

    def test_unknown_position_does_not_add_fake_animated_results(self):
        from src.services.maturity import summarize
        from src.ui.executive.maturity import charts_html,kpis_html
        p=dict(position_date=None,position_date_status='unknown')
        r=dict(publication=p,filters={},**summarize([],p))
        self.assertEqual(charts_html(r),'')
        self.assertNotIn('data-bmt-stage-card',kpis_html(r))
        self.assertNotIn('data-bmt-count',kpis_html(r))

    def test_embedded_comparison_keeps_monitoring_owner(self):
        from src.ui.executive.simulation import comparison_html
        html=comparison_html([],publication=dict(publication_id=1),motion_page='Pemantauan Pembiayaan')
        self.assertIn('data-bmt-page="Pemantauan Pembiayaan"',html)
        self.assertNotIn('data-bmt-page="Simulasi Jadwal"',html)

    def test_marketing_and_monitoring_segment_cards_expose_stable_stage_motion(self):
        from src.services.marketing_groups import summarize as marketing_summarize
        from src.ui.executive.marketing import quality_card_html
        from src.ui.executive.marketing_workload import workload_html
        from src.ui.executive.monitoring import segment_profile_html
        publication = dict(publication_id=1, dataset_version_id=2)
        m_res = dict(
            publication=publication, filters={},
            **marketing_summarize([
                dict(active_fact_id=1, marketing_id=1, marketing_name='Andi', outstanding_principal=Decimal('1000000'), overdue_principal=Decimal('250000'), collectibility_code='KL'),
                dict(active_fact_id=2, marketing_id=1, marketing_name='Andi', outstanding_principal=Decimal('3000000'), overdue_principal=Decimal('0'), collectibility_code='L'),
            ]),
        )
        card_html = quality_card_html(m_res['groups'][0], result=m_res)
        self.assertIn('data-bmt-quality-donut', card_html)
        self.assertIn('data-bmt-count=', card_html)
        wl_html = workload_html(m_res)
        self.assertIn('data-bmt-stage-bar-rtl', wl_html)
        self.assertIn('data-bmt-stage-bar ', wl_html)

        profile = {
            'overdue_principal': Decimal('1500000'),
            'groups': {
                'major_priority': {'contracts': 1, 'overdue_principal': Decimal('1000000')},
                'moderate_severe': {'contracts': 1, 'overdue_principal': Decimal('500000')},
                'partial': {'contracts': 0, 'overdue_principal': Decimal('0')},
            },
        }
        base_res = dict(publication=publication, filters={'scope': 'review', 'segment': 'all'})
        sel_res = dict(publication=publication, filters={'scope': 'review', 'segment': 'major_priority'})
        html_all = segment_profile_html(profile, 'all', result=base_res)
        html_sel = segment_profile_html(profile, 'major_priority', result=sel_res)
        self.assertIn('data-bmt-stage-card', html_all)
        self.assertIn('data-bmt-count=', html_all)
        # Toggling segment selection must keep the same motion snapshot so count-up never replays.
        import re
        snap_all = re.search(r'data-bmt-snapshot="([^"]+)"', html_all).group(1)
        snap_sel = re.search(r'data-bmt-snapshot="([^"]+)"', html_sel).group(1)
        self.assertEqual(snap_all, snap_sel)

