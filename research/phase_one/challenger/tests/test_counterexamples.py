"""The smallest cases where strict, bounded-fault reasoning goes wrong or goes silent.

Every reading is at one input, so each can be checked by hand: a rule passes through at most one
of two different values there and misses the rest. All verdicts come from the official oracle, not
from our kernels, so these are properties of the semantics and not of any implementation.
"""

import unittest

from genesis.oracle.version_space import label, version_space

from .support import rec


def labels(*values):
    """Official labels for readings of f(0), with the fault bound at 2. None when no rule fits."""
    records = [rec(i + 1, [0], v) for i, v in enumerate(values)]
    rules = version_space(1, records)
    return [label([r["id"] in missed for missed in rules.values()]) for r in records] if rules else None


RIGHT, WRONG, OPEN = "consistent", "contradictory", "undetermined"


class Counterexamples(unittest.TestCase):
    def test_withdrawing_a_right_record_voids_a_proved_label(self):
        """Rules through 9 miss three records, then only two. Nothing about the 9 itself changed."""
        self.assertEqual(labels(5, 5, 5, 9), [RIGHT, RIGHT, RIGHT, WRONG])
        self.assertEqual(labels(5, 5, 9), [OPEN, OPEN, OPEN])

    def test_one_fault_too_many_convicts_the_only_right_record_without_an_alarm(self):
        """The value is 5. Three faults agree on 9, one more than the bound allows."""
        self.assertEqual(labels(5, 9, 9, 9), [WRONG, RIGHT, RIGHT, RIGHT])

    def test_one_copied_source_overrules_two_independent_ones(self):
        """Two sources read 5. A third reads 9 and is recorded three times."""
        self.assertEqual(labels(5, 5, 9, 9, 9), [WRONG, WRONG, RIGHT, RIGHT, RIGHT])
        self.assertEqual(labels(5, 5, 9), [OPEN, OPEN, OPEN])  # the same evidence, each source once

    def test_withdrawing_the_exposed_copy_leaves_the_others_in_charge(self):
        """Recorded four times and caught once, the same wrong source still wins."""
        self.assertEqual(labels(5, 5, 9, 9, 9), labels(5, 5, 9, 9, 9, 9)[:-1])

    def test_strict_answers_stay_open_at_two_to_one(self):
        """One wrong reading explains 5, 5, 9 better than two do. Strict semantics may not say so."""
        self.assertEqual(labels(5, 5, 9), [OPEN, OPEN, OPEN])

    def test_scattered_extra_faults_do_raise_the_alarm(self):
        """The bound fails loudly when the faults disagree with each other."""
        self.assertIsNone(labels(5, 7, 9, 11))


if __name__ == "__main__":
    unittest.main()
