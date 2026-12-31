import unittest

from lab import analyze


class Ratios(unittest.TestCase):
    def test_pooled_ratio_weights_worlds_by_size(self):
        r = analyze.ratio([1, 30], [10, 30])
        self.assertEqual(r["ratio"], 0.775)

    def test_interval_brackets_the_estimate_and_is_reproducible(self):
        x, y = [5, 6, 7, 9, 4, 8], [10, 11, 12, 13, 9, 15]
        r = analyze.ratio(x, y)
        self.assertLess(r["low"], r["ratio"])
        self.assertGreater(r["high"], r["ratio"])
        self.assertEqual(r, analyze.ratio(x, y))

    def test_identical_series_have_no_spread(self):
        self.assertEqual(analyze.ratio([3, 4], [3, 4]), {"ratio": 1.0, "low": 1.0, "high": 1.0})


class Gates(unittest.TestCase):
    good = {"exact": True, "rival": {"ratio": 0.8, "low": 0.7, "high": 0.9}, "cpu": 0.9, "ablation": 0.9}

    def test_all_gates_must_pass(self):
        self.assertTrue(analyze.gates(**self.good)["passes"])

    def test_each_gate_can_fail_alone(self):
        for change in (
            {"exact": False},
            {"rival": {"ratio": 0.91, "low": 0.8, "high": 0.99}},
            {"rival": {"ratio": 0.8, "low": 0.5, "high": 1.01}},
            {"cpu": 1.0},
            {"ablation": 0.96},
        ):
            self.assertFalse(analyze.gates(**{**self.good, **change})["passes"], change)


if __name__ == "__main__":
    unittest.main()
