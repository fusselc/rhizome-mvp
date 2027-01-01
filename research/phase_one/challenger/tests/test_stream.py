"""The stream adapter must give Group B's own reports and audits, event by event."""

import random
import unittest

from genesis.contract.families import signature
from genesis.oracle.version_space import label, version_space

from .. import history
from ..events import events
from ..kernels.space import space_for
from ..stream import CountsStream
from .support import random_records


def conclusion(arity, rows):
    meanings = {signature(*rule) for rule in version_space(arity, rows)}
    return meanings.pop() if len(meanings) == 1 else None


class Stream(unittest.TestCase):
    def streams(self):
        for seed in range(6):
            arity = 1 + seed % 2
            yield arity, list(events(random_records(300 + seed, arity, 12, seed % 3), 0.3, seed))

    def test_report_equals_the_oracle(self):
        for arity, stream in self.streams():
            system, live = CountsStream(arity), {}
            for kind, r in stream:
                live.update({r["id"]: r}) if kind == "add" else live.pop(r["id"])
                system.apply(kind, r)
                rules = version_space(arity, list(live.values()))
                one = len({signature(*rule) for rule in rules}) == 1
                self.assertEqual(system.report(), {
                    "status": "determined" if one else "underdetermined",
                    "rules": rules,
                    "labels": {rid: label([rid in missed for missed in rules.values()]) for rid in live},
                })

    def test_audit_equals_leaving_each_record_out(self):
        changes = 0
        for arity, stream in self.streams():
            system, live = CountsStream(arity), {}
            for kind, r in stream:
                live.update({r["id"]: r}) if kind == "add" else live.pop(r["id"])
                system.apply(kind, r)
                if len(live) < 5:
                    continue
                rows = list(live.values())
                now = conclusion(arity, rows)
                want = {r["id"]: conclusion(arity, [x for x in rows if x is not r]) != now for r in rows}
                changes += sum(want.values())
                self.assertEqual(system.audit(), want)
        self.assertGreater(changes, 0)

    @unittest.skipUnless(history.available(), "the historical commits are not in this clone")
    def test_same_output_as_group_b(self):
        for arity, stream in self.streams():
            mine, theirs = CountsStream(arity), history.group_b("stream").SYSTEMS["ledger"](arity)
            for kind, r in stream:
                mine.apply(kind, r)
                theirs.apply(kind, r)
                self.assertEqual(mine.report(), theirs.report())
                self.assertEqual(mine.audit(), theirs.audit())


class SameFunction(unittest.TestCase):
    def test_bitmap_of_rules_equal_to_a_rule(self):
        rng = random.Random(5)
        for arity in (1, 2):
            space = space_for(arity)
            rules = list(space.members(space.valid))
            for rule in rng.sample(rules, 4):
                want = {r for r in rules if signature(*r) == signature(*rule)}
                self.assertEqual(set(space.members(space.equal_to(rule))), want)


if __name__ == "__main__":
    unittest.main()
