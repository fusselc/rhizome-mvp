"""Hand-checkable behaviour behind the limitation experiments."""

import unittest

from genesis.contract.families import FAMILIES

from .. import limits
from ..bakeoff import in_fork
from ..kernels.consensus import Consensus
from ..kernels.counts import Counts
from .support import rec


class SourceCounting(unittest.TestCase):
    def test_copies_of_one_source_count_once(self):
        """f(0) is read as 5 by three sources and as 9 by one source in four copies.

        Per record, a rule through 9 misses three and a rule through 5 misses four, so with
        k = 2 nothing fits. Per source, 5 misses one and 9 misses three: 5 wins.
        """
        records = [rec(i, [0], 5) for i in (1, 2, 3)] + [rec(i, [0], 9) for i in (4, 5, 6, 7)]
        source = {r["id"]: r["id"] for r in records[:3]} | {r["id"]: "R004" for r in records[3:]}
        case = {"arity": 1, "records": records, "source": source}
        self.assertEqual(limits.per_source(case, 2), {
            **{f"R00{i}": "consistent" for i in (1, 2, 3)}, **{f"R00{i}": "contradictory" for i in (4, 5, 6, 7)}})
        kernel = Counts(1)
        for r in records:
            kernel.add(r)
        self.assertEqual(kernel.report(2)[0], "empty")


class Mistakes(unittest.TestCase):
    def test_only_definite_labels_count(self):
        labels = {"R001": "consistent", "R002": "contradictory", "R003": "undetermined", "R004": "consistent"}
        self.assertEqual(limits.mistakes(labels, {"R001", "R003"}), (2, 3))


class Posterior(unittest.TestCase):
    def test_split_evidence_gives_even_odds_and_agreement_gives_certainty(self):
        kernel = Counts(1)
        records = [rec(i + 1, [x], v) for i, (x, v) in enumerate([(0, 5), (0, 5), (0, 9), (0, 9)])]
        for r in records:
            kernel.add(r)
        odds = limits.chance_false(kernel, records, 2)
        self.assertAlmostEqual(odds["R001"] + odds["R003"], 1, places=2)
        kernel.retract(records[3])
        self.assertLess(limits.chance_false(kernel, records[:3], 2)["R001"], 0.05)


class ScaledFamilies(unittest.TestCase):
    def test_space_grows_as_asked_and_kernels_still_agree(self):
        before = dict(FAMILIES)
        small, _ = in_fork(limits.scaled_agreement, 1)
        large, disagreements = in_fork(limits.scaled_agreement, 4)
        self.assertEqual(disagreements, 0)
        self.assertGreater(large, 3 * small)
        self.assertEqual(FAMILIES, before)


if __name__ == "__main__":
    unittest.main()
