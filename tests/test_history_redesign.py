"""History presentation contracts: source dates, publication status and lazy detail."""
from datetime import date,datetime
import unittest
import os
from unittest.mock import patch


class HistoryPresentationTests(unittest.TestCase):
    def row(self):
        return dict(publication_id=7,dataset_version_id=4,report_name='<Laporan utama>',contracts=3,
            position_date=None,position_date_status='unknown',export_date=None,export_period_text=None,
            created_at=datetime(2026,1,1),published_at=datetime(2026,1,3),schema_version='v1',
            mapping_version='v1',validation_rule_version='v1',status='published',
            sources=[dict(filename='sumber.xls',sheet='SQLRESULT',uploaded_at=datetime(2026,1,2))])

    def test_report_name_event_dates_and_current_are_distinct(self):
        from src.ui.executive.history_trends import reports_html
        r=self.row();html=reports_html([r],dict(publication_id=7))
        self.assertIn('&lt;Laporan utama&gt;',html)
        self.assertIn('02-01-2026',html);self.assertIn('03-01-2026',html)
        self.assertIn('Belum dikonfirmasi',html);self.assertIn('Dipakai dashboard',html)
        self.assertIn('Pernah diterbitkan',reports_html([r],dict(publication_id=8)))

    def test_empty_unknown_and_confirmed_dates_are_not_invented(self):
        from src.ui.executive.history_trends import reports_html,position_text,detail_html
        r=self.row();r['sources']=[];r['report_name']=None;r['published_at']=None
        html=reports_html([r],None)
        self.assertIn('Belum tercatat',html);self.assertIn('Belum dikonfirmasi',html)
        self.assertIn('Belum ada laporan',reports_html([],None))
        r['position_date']=date(2026,1,31);r['position_date_status']='inferred'
        self.assertIn('Belum dikonfirmasi',position_text(r))
        r['position_date_status']='confirmed';self.assertEqual(position_text(r),'31-01-2026')
        self.assertIn('31-01-2026',detail_html(r,None))


from tests.test_history_trends import HistoryTrendsMySQLTests


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB only')
class HistoryRedesignMySQLTests(HistoryTrendsMySQLTests):
    def test_detail_is_lazy_and_reopens_against_new_publication(self):
        from src.ui.executive.history_trends import detail_html,event_rows
        with patch('src.ui.executive.history_trends.detail_html',wraps=detail_html) as detail,patch('src.ui.executive.history_trends.event_rows',wraps=event_rows) as events:
            app=self.app();app.switch_page('pages/executive/history_trends.py').run()
            self.assertFalse(app.exception);detail.assert_not_called();events.assert_not_called()
            self.assertEqual(len(app.dataframe),0);self.assertEqual(len(app.selectbox),0)
            stored=self.portfolio()
            app.session_state['trend_report_details']=True;app.run()
            self.assertFalse(app.exception);self.assertEqual(detail.call_count,1)
            self.assertEqual(detail.call_args.args[1]['publication_id'],stored['publication'])
            events.assert_not_called();self.assertEqual(len(app.dataframe),0)
            app.session_state['trend_report_details']=False;app.run()
            self.assertEqual(detail.call_count,1);self.assertEqual(len(app.selectbox),0)

    def test_names_and_corrections_do_not_create_comparable_periods(self):
        with self.factory() as c:
            with c.cursor() as q:
                q.execute('UPDATE dataset_versions SET report_name=%s,position_date=%s,position_date_status=%s WHERE dataset_version_id=%s',('Named <report>',date(2026,1,31),'confirmed',self.stored['dataset']))
            c.commit()
        old=self.read();self.assertEqual(old['reports'][0]['report_name'],'Named <report>')
        self.portfolio();r=self.read()
        self.assertFalse(r['readiness']['available']);self.assertEqual(r['readiness']['distinct_confirmed_positions'],1)


if __name__=='__main__':unittest.main()
