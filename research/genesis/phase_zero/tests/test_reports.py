"""The two reporting tools: do they measure what they say?"""

import copy
import unittest

from genesis import characterize, controls
from genesis.contract.packet import SYSTEMS

from .support import dev_world, isolation_expected


class Controls(unittest.TestCase):
    def test_auc_by_hand(self):
        self.assertEqual(controls.auc([1, 2, 3, 4], [0, 0, 1, 1]), 1.0)
        self.assertEqual(controls.auc([4, 3, 2, 1], [0, 0, 1, 1]), 0.0)
        self.assertEqual(controls.auc([5, 5, 5, 5], [0, 1, 0, 1]), 0.5)
        self.assertEqual(controls.auc([1, 2, 3], [0, 1, 0]), 0.5)  # beats one negative, loses to one
        self.assertIsNone(controls.auc([1, 2], [1, 1]))

    def test_a_planted_shortcut_is_found_and_noise_is_not(self):
        """Positive and negative control for the learned predictor itself."""

        def world(n, informative):
            laws = []
            for i in range(8):
                label = controls.DRBG(f"dev:{n}|{i}|label").below(2) == 1
                noise = controls.DRBG(f"dev:{n}|{i}|noise").below(100)
                laws.append({"label": label, "metadata": {"a": noise + 200 * label * informative, "b": i}})
            return {"laws": laws}

        for informative, low, high in ((1, 0.99, 1.0), (0, 0.35, 0.65)):
            train, test = [world(n, informative) for n in range(40)], [world(n, informative) for n in range(40, 80)]
            self.assertTrue(low <= controls.learned(train, test, ["metadata"])["auc"] <= high)

    def test_metadata_features_never_read_a_value(self):
        packet, _ = dev_world(1)
        altered = copy.deepcopy(packet)
        for r in altered["records"]:
            r["value"] = 7
        reach = {"claims": {}, "readings": {}}
        for law in packet["laws"]:
            before, after = (controls._law_features(p, law, 0, reach)[0] for p in (packet, altered))
            self.assertEqual(before, after)


@unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
class Characterization(unittest.TestCase):
    def test_every_system_is_reported_and_ties_are_counted(self):
        runs = [characterize.run_one(("nothing", 1)), characterize.run_one(("baseline", 1))]
        for run, solved in zip(runs, (0, 8)):
            got = characterize.summarise([run])
            self.assertEqual(tuple(got["systems"]), SYSTEMS)
            for s in got["systems"].values():
                self.assertEqual((s["rules"]["num"], s["rules"]["den"]), (solved, 8))
            for row in got["comparisons"].values():
                self.assertEqual(row["rules"], {"win": 0, "tie": 1, "loss": 0, "nothing to measure": 0})
        text = characterize.tables({"nothing": characterize.summarise(runs[:1])})
        self.assertEqual(text.count("| nothing | no allowance |"), len(SYSTEMS))


if __name__ == "__main__":
    unittest.main()
