"""Synthetic arithmetic only; no private evidence, model, DB or application."""
import unittest,math

class RankingExplorationTests(unittest.TestCase):
    def analyze(self,labels,scores):
        from scripts.analyze_lightgbm_ranking import analyze
        return analyze(labels,scores)

    def test_all_prespecified_sizes_use_ceil_and_reconcile(self):
        r=self.analyze([1,0,0,1,0,1,0,0,0,1,0],[1-i/11 for i in range(11)])
        self.assertEqual([row['k'] for row in r['results']],[1,2,3])
        self.assertEqual([row['coverage_percent'] for row in r['results']],[5,10,20])
        for row in r['results']:
            self.assertEqual(row['late_selected']+row['on_time_selected'],row['k'])
            self.assertEqual(row['late_selected']+row['late_not_selected'],4)
            self.assertAlmostEqual(row['random_expected_late'],row['k']*4/11)
            self.assertAlmostEqual(row['lift'],row['precision']/(4/11))

    def test_ties_follow_original_position_not_labels_or_indices(self):
        labels=[0,1]+[0]*18;scores=[.9,.9]+[.1]*18
        r=self.analyze(labels,scores);a=r['results'][0]
        self.assertEqual(a['k'],1);self.assertEqual(a['late_selected'],0)
        self.assertEqual((a['tie']['crosses_boundary'],a['tie']['late_min'],a['tie']['late_max']),(True,0,1))
        opposite=self.analyze([1,0]+[0]*18,scores)['results'][0]
        self.assertEqual(opposite['late_selected'],1)
        # At K=2 the whole first tie group is selected, so no crossing.
        self.assertFalse(r['results'][1]['tie']['crosses_boundary'])

    def test_sensitive_tie_bounds_include_fixed_rows_above_cutoff(self):
        labels=[1,0,1,0]+[0]*16;scores=[1,.8,.8,.8]+[.1]*16
        row=self.analyze(labels,scores)['results'][1]
        self.assertEqual(row['k'],2)
        self.assertEqual((row['tie']['above_count'],row['tie']['group_count'],row['tie']['slots']), (1,3,1))
        self.assertEqual((row['tie']['late_min'],row['tie']['late_max']),(1,2))
        self.assertEqual(row['late_selected'],1)

    def test_perfect_and_constant_ranking_have_expected_gains_and_lift(self):
        perfect=self.analyze([0]*80+[1]*20,[0]*80+[1]*20)
        self.assertEqual(perfect['results'][2]['late_selected'],20)
        self.assertEqual(perfect['results'][2]['recall'],1)
        self.assertEqual(perfect['results'][2]['lift'],5)
        self.assertEqual(perfect['curve'][0],dict(inspected_fraction=0,gain_fraction=0))
        self.assertEqual(perfect['curve'][-1],dict(inspected_fraction=1,gain_fraction=1))
        constant=self.analyze([1,0]*50,[.5]*100)
        self.assertEqual(constant['results'][1]['lift'],1)
        self.assertTrue(constant['results'][1]['tie']['crosses_boundary'])

    def test_zero_positives_is_unavailable_not_infinite_lift(self):
        r=self.analyze([0,0],[.3,.2])
        for row in r['results']:
            self.assertIsNone(row['lift']);self.assertIsNone(row['recall'])
            self.assertEqual(row['random_expected_late'],0)
        self.assertIsNone(r['curve'])

    def test_tie_bounds_match_exhaustive_synthetic_subset_oracle(self):
        from itertools import combinations
        labels=[1]*7+[0]*13;r=self.analyze(labels,[.5]*20)
        for row in r['results']:
            values=[sum(labels[i] for i in selection) for selection in combinations(range(20),row['k'])]
            self.assertEqual((row['tie']['late_min'],row['tie']['late_max']),(min(values),max(values)))

    def test_invalid_alignment_labels_scores_and_empty_rejected(self):
        for labels,scores in (([],[]),([0],[]),([2],[.2]),([True],[.3]),([1],[math.nan]),([0],[math.inf]),([1],[-.1]),([1],[1.1])):
            with self.subTest(labels=labels,scores=scores),self.assertRaises(ValueError):self.analyze(labels,scores)

if __name__=='__main__':unittest.main(verbosity=2)
