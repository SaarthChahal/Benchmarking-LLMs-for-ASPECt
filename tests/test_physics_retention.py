from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
import sys

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo))
from latest.comprehensive_metrics import metrics


class PhysicsRetentionTests(TestCase):
    def test_zero_scores_are_equal(self):
        self.check_scores(0.0, 0.0, 1.0)

    def test_equal_small_scores_are_equal(self):
        self.check_scores(1e-12, 1e-12, 1.0)

    def test_one_zero_score_has_no_retention(self):
        self.check_scores(0.0, 0.5, 0.0)

    def test_normal_ratio_is_preserved(self):
        self.check_scores(0.8, 0.4, 0.5)

    def test_missing_score_still_reports_no_retention(self):
        self.check_scores(None, 0.5, 0.0)

    def check_scores(self, baseline, regenerated, expected):
        example = repo / 'examples/annulus'
        with patch.object(metrics, '_safe_physics_plausibility_score', side_effect=[{'PPS': baseline}, {'PPS': regenerated}]):
            row = metrics.regenerated_prm_metrics(example / 'source.prm', example / 'regenerated.prm')
        self.assertEqual(row['physics_retention'], expected)


if __name__ == '__main__':
    main()
