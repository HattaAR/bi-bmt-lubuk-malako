"""Unit tests for deterministic K-Means priority segmentation of review contracts."""
from decimal import Decimal
import unittest
from src.services.segmentation import SEGMENT_KEYS, SEGMENT_LABELS, segment_review_contracts


def _row(fid, outstanding, overdue, code='L'):
    return {
        'active_fact_id': fid,
        'outstanding_principal': Decimal(str(outstanding)),
        'overdue_principal': Decimal(str(overdue)),
        'collectibility_code': code,
    }


def _realistic_synthetic_rows():
    """Three clear clusters plus non-review Lancar rows to test filtering & labeling."""
    rows = []
    fid = 1
    # 4 Tunggakan besar: high proportion (100%), large arrears (20M - 28M)
    for amt in (20_000_000, 22_000_000, 25_000_000, 28_000_000):
        rows.append(_row(fid, amt, amt, 'M'))
        fid += 1
    # 6 Tunggakan kecil-menengah: high proportion (90%-100%), medium-small arrears (1.5M - 4M)
    for amt in (1_500_000, 2_000_000, 2_500_000, 3_000_000, 3_500_000, 4_000_000):
        rows.append(_row(fid, amt, amt, 'D'))
        fid += 1
    # 10 Tunggakan sebagian: low proportion (~10%-20%), small arrears relative to balance
    for out, ovd in (
        (10_000_000, 1_000_000), (12_000_000, 1_200_000), (8_000_000, 800_000),
        (15_000_000, 1_500_000), (20_000_000, 2_500_000), (9_000_000, 1_100_000),
        (11_000_000, 1_400_000), (7_000_000, 700_000), (14_000_000, 2_100_000),
        (16_000_000, 2_400_000),
    ):
        rows.append(_row(fid, out, ovd, 'L'))
        fid += 1
    # Non-review Lancar contracts with zero arrears (must be ignored completely)
    for out in (5_000_000, 15_000_000, 30_000_000):
        rows.append(_row(fid, out, 0, 'L'))
        fid += 1
    return rows


class SegmentationTests(unittest.TestCase):
    def test_deterministic_semantic_labels_and_reconciliation(self):
        rows = _realistic_synthetic_rows()
        forward = segment_review_contracts(rows, dataset_version_id=101)
        reversed_result = segment_review_contracts(list(reversed(rows)), dataset_version_id=101)

        self.assertEqual(forward['status'], 'available')
        self.assertEqual(forward['review_contracts'], 20)
        self.assertEqual(forward['evaluated_contracts'], 20)
        self.assertEqual(forward['excluded_contracts'], 0)
        self.assertEqual(forward['assignments'], reversed_result['assignments'])
        self.assertEqual(forward['silhouette_score'], reversed_result['silhouette_score'])
        self.assertGreater(forward['silhouette_score'], Decimal('0.50'))

        # Non-review contracts (IDs 21, 22, 23) must never receive a segment label.
        for non_review_id in (21, 22, 23):
            self.assertNotIn(non_review_id, forward['assignments'])

        keys = tuple(s['key'] for s in forward['segments'])
        self.assertEqual(keys, SEGMENT_KEYS)
        by_key = {s['key']: s for s in forward['segments']}
        self.assertEqual(by_key['major_priority']['label'], 'Tunggakan besar')
        self.assertEqual(by_key['moderate_severe']['label'], 'Tunggakan kecil–menengah')
        self.assertEqual(by_key['partial']['label'], 'Tunggakan sebagian')
        for seg in forward['segments']:
            self.assertNotIn('Cluster', seg['label'])

        self.assertEqual(by_key['major_priority']['contracts'], 4)
        self.assertEqual(by_key['moderate_severe']['contracts'], 6)
        self.assertEqual(by_key['partial']['contracts'], 10)
        self.assertEqual(
            sum(s['total_overdue'] for s in forward['segments']),
            forward['total_overdue'],
        )
        self.assertAlmostEqual(
            float(sum(s['arrears_share_percent'] for s in forward['segments'])),
            100.0,
            places=2,
        )

    def test_excludes_invalid_review_contracts_without_crashing(self):
        rows = _realistic_synthetic_rows()
        rows.extend([
            _row(901, 0, 100_000, 'KL'),          # saldo <= 0
            _row(902, 500_000, 600_000, 'M'),     # tunggakan > saldo
            _row(903, 500_000, -10_000, 'D'),     # tunggakan < 0
            {'active_fact_id': 904, 'outstanding_principal': None, 'overdue_principal': Decimal('1000'), 'collectibility_code': 'M'},
        ])
        result = segment_review_contracts(rows, dataset_version_id=102)
        self.assertEqual(result['status'], 'available')
        self.assertEqual(result['evaluated_contracts'], 20)
        self.assertEqual(result['excluded_contracts'], 4)
        for bad_id in (901, 902, 903, 904):
            self.assertNotIn(bad_id, result['assignments'])

    def test_fallback_for_fewer_than_three_valid_contracts_or_zero_variance(self):
        for count in (0, 1, 2):
            with self.subTest(count=count):
                rows = [_row(i + 1, 1_000_000 * (i + 1), 500_000 * (i + 1), 'KL') for i in range(count)]
                result = segment_review_contracts(rows, dataset_version_id=200 + count)
                self.assertEqual(result['status'], 'insufficient_data')
                self.assertEqual(result['assignments'], {})
                self.assertEqual(result['segments'], [])
                self.assertIsNone(result['silhouette_score'])

        # Zero variance (5 identical review contracts)
        identical = [_row(i + 1, 5_000_000, 1_000_000, 'KL') for i in range(5)]
        zero_var = segment_review_contracts(identical, dataset_version_id=210)
        self.assertEqual(zero_var['status'], 'insufficient_data')
        self.assertEqual(zero_var['assignments'], {})
        self.assertIsNone(zero_var['silhouette_score'])

        # Only 2 distinct feature vectors across 6 contracts
        two_points = [_row(i + 1, 5_000_000, 1_000_000 if i < 3 else 5_000_000, 'M') for i in range(6)]
        two_pts = segment_review_contracts(two_points, dataset_version_id=211)
        self.assertEqual(two_pts['status'], 'insufficient_data')
        self.assertEqual(two_pts['assignments'], {})

        # Exactly 3 distinct valid contracts: K-Means succeeds while silhouette is safely None.
        exactly_three = [
            _row(1, 20_000_000, 20_000_000, 'M'),
            _row(2, 2_000_000, 2_000_000, 'D'),
            _row(3, 10_000_000, 1_000_000, 'L'),
        ]
        three_res = segment_review_contracts(exactly_three, dataset_version_id=212)
        self.assertEqual(three_res['status'], 'available')
        self.assertEqual(three_res['evaluated_contracts'], 3)
        self.assertIsNone(three_res['silhouette_score'])
        self.assertEqual(set(three_res['assignments'].values()), set(SEGMENT_KEYS))

    def test_result_clone_prevents_cache_mutation(self):
        rows = _realistic_synthetic_rows()
        first = segment_review_contracts(rows, dataset_version_id=301)
        first['assignments'][1] = 'mutated'
        first['segments'].clear()
        second = segment_review_contracts(rows, dataset_version_id=301)
        self.assertIn(second['assignments'][1], SEGMENT_LABELS)
        self.assertEqual(len(second['segments']), 3)


if __name__ == '__main__':
    unittest.main()
