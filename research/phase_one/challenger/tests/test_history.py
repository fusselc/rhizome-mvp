import unittest

from genesis.contract.codec import dumps
from genesis.generator.world import generate

from .. import history


@unittest.skipUnless(history.available(), "the historical commits are not in this clone")
class History(unittest.TestCase):
    def test_sources_are_the_pinned_bytes(self):
        text = (history.root(history.ASTRA) / "research/astra/solver.py").read_bytes()
        self.assertEqual(text, history.show(history.ASTRA, "research/astra/solver.py"))

    def test_group_a_runs_unmodified(self):
        packet, _ = generate("dev:1")
        answer = history.astra().solve(packet, "frontier")
        self.assertEqual(set(answer["claims"]), set(packet["queries"]))

    def test_group_b_runs_unmodified(self):
        self.assertEqual(set(history.group_b("stream").SYSTEMS) >= {"ledger", "view", "live", "recompute"}, True)

    def test_sandboxed_group_a_matches_the_direct_call(self):
        packet, _ = generate("dev:1")
        result = history.run_astra(dumps(packet), "frontier")
        self.assertEqual(result["outcome"], "ok", result["stderr"])
        self.assertEqual(result["stdout"], dumps(history.astra().solve(packet, "frontier")))


if __name__ == "__main__":
    unittest.main()
