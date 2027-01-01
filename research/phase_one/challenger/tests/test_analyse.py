import unittest

from .. import analyse


class Intervals(unittest.TestCase):
    def test_a_constant_difference_has_no_width(self):
        rows = {s: {"a": [8, 10], "b": [6, 10]} for s in range(30)}
        self.assertEqual(analyse.points(rows, "a", "b"), [20.0, 20.0, 20.0])

    def test_seeds_are_resampled_whole(self):
        # Ten seeds all right, ten all wrong: the spread is that of twenty seeds, not of 2,000 items.
        rows = {s: {"a": [100 * (s < 10), 100], "b": [0, 100]} for s in range(20)}
        middle, low, high = analyse.points(rows, "a", "b")
        self.assertEqual(middle, 50.0)
        self.assertLess(low, 32)
        self.assertGreater(high, 68)

    def test_ratios_are_paired_by_packet(self):
        ours, theirs = {1: 1.0, 2: 10.0, 3: 100.0}, {1: 2.0, 2: 20.0, 3: 200.0}
        self.assertEqual(analyse.ratio(ours, theirs), [0.5, 0.5, 0.5])

    def test_the_interval_is_the_same_every_time(self):
        rows = {s: {"a": [s % 7, 10], "b": [s % 5, 10]} for s in range(30)}
        self.assertEqual(analyse.points(rows, "a", "b"), analyse.points(rows, "a", "b"))


if __name__ == "__main__":
    unittest.main()
