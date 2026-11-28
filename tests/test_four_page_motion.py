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
        self.assertIn('data-bmt-stage-card',kpis_html(r))
        from src.services.concentration_groups import summarize
        from src.ui.executive.concentration_analysis import ranking_html as concentration
        r=dict(publication=publication,filters={},**summarize([dict(sector_id=1,sector_name='Fiktif',outstanding_principal=Decimal(100),overdue_principal=Decimal(5))]))
        html=concentration(r,'sector')
        self.assertIn('data-bmt-stage-enter',html)
        self.assertIn('data-bmt-root-id="concentration-sector-ranking"',html)
        self.assertIn('data-bmt-root-id="concentration-tenor-ranking"',concentration(r,'tenor'))
        self.assertIn('data-group="1"',html)
        self.assertIn('>100,00% dari total</small>',html)
        self.assertNotIn('data-bmt-stage-bar',html)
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

