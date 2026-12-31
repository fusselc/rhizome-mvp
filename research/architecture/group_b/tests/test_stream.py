import ast
import unittest
from pathlib import Path

from genesis.contract.families import signature
from genesis.contract.packet import MAX_FAULTS
from genesis.oracle.version_space import label, version_space

from lab import stream
from lab.events import make_stream

from .test_static import rec, world


def laws_of(seed):
    packet, _ = world(seed)
    for law in packet["laws"]:
        yield law["arity"], sorted((r for r in packet["records"] if r["law"] == law["id"]), key=lambda r: r["id"])


def expected(arity, live):
    space = version_space(arity, live)
    meanings = {signature(*rule) for rule in space}
    return {
        "status": "determined" if len(meanings) == 1 else "underdetermined",
        "rules": space,
        "labels": {r["id"]: label([r["id"] in v for v in space.values()]) for r in live},
    }


def conclusion(arity, live):
    meanings = {signature(*rule) for rule in version_space(arity, live)}
    return meanings.pop() if len(meanings) == 1 else None


class Streams(unittest.TestCase):
    def test_shape(self):
        for _, rows in laws_of(2001):
            events = make_stream("t", rows, 30)
            live = set()
            retracted = set()
            for n, (kind, r) in enumerate(events):
                if kind == "add":
                    self.assertNotIn(r["id"], live | retracted)
                    live.add(r["id"])
                else:
                    live.remove(r["id"])
                    retracted.add(r["id"])
                    self.assertGreaterEqual(len(live), 3)
            self.assertEqual(live | retracted, {r["id"] for r in rows})
            self.assertEqual(events, make_stream("t", rows, 30))

    def test_no_retraction_at_zero(self):
        for _, rows in laws_of(2001):
            self.assertEqual({k for k, _ in make_stream("t", rows, 0)}, {"add"})


class Exactness(unittest.TestCase):
    def test_every_report_and_audit_matches_the_oracle(self):
        for n, (arity, rows) in enumerate(laws_of(2004)):
            if n >= 4:
                break
            systems = {name: make(arity) for name, make in stream.SYSTEMS.items()}
            live = {}
            for kind, r in make_stream(f"x{n}", rows, 30):
                live.update({r["id"]: r}) if kind == "add" else live.pop(r["id"])
                want = expected(arity, list(live.values()))
                for name, system in systems.items():
                    system.apply(kind, r)
                    with self.subTest(law=n, system=name, live=len(live)):
                        self.assertEqual(system.report(), want)
            now = conclusion(arity, list(live.values()))
            want = {rid: conclusion(arity, [r for r in live.values() if r["id"] != rid]) != now for rid in live}
            for name, system in systems.items():
                self.assertEqual(system.audit(), want, name)
                self.assertEqual(system.report(), expected(arity, list(live.values())), f"{name} after audit")


class Costs(unittest.TestCase):
    def units(self, name, rho, seed=2005):
        total = 0
        for n, (arity, rows) in enumerate(laws_of(seed)):
            system = stream.SYSTEMS[name](arity)
            for kind, r in make_stream(f"c{n}", rows, rho):
                system.apply(kind, r)
            total += system.units
        return total

    def test_what_holds_by_construction(self):
        self.assertEqual(self.units("ledger", 0), self.units("live", 0))
        self.assertLessEqual(self.units("ledger", 30), self.units("view", 30))
        self.assertLessEqual(self.units("ledger", 30), self.units("live", 30))

    def test_view_checks_each_record_once_against_every_prefix(self):
        system = stream.SYSTEMS["view"](2)
        system.apply("add", {"id": "R1", "inputs": [1, 1], "value": 3, "tolerance": 0})
        self.assertEqual(system.units, 13 * 13 + 5 * 13)
        self.assertEqual(system.cells, system.units)

    def test_nothing_is_remembered_by_recompute(self):
        system = stream.SYSTEMS["recompute"](1)
        for x in range(5):
            system.apply("add", rec(f"R{x}", x, x))
        self.assertEqual(system.cells, 0)

    def test_an_excluded_prefix_is_not_checked_again(self):
        live, ledger = stream.SYSTEMS["live"](1), stream.SYSTEMS["ledger"](1)
        rows = [rec(f"R{x}", x, 2 * x + 1) for x in range(9)]
        for r in rows:
            live.apply("add", r)
            ledger.apply("add", r)
        before = ledger.units
        ledger.apply("retract", rows[0])
        live_before = live.units
        live.apply("retract", rows[0])
        self.assertLess(ledger.units - before, live.units - live_before)


    def test_every_system_may_stop_an_audit_early(self):
        """An open law is settled by two differing rules, so no system needs its full search."""
        for name in ("recompute", "live"):
            system = stream.SYSTEMS[name](1)
            for x in range(4):
                system.apply("add", rec(f"R{x}", x, 2 * x + 1))
            full = stream.SYSTEMS["recompute"](1)
            for x in range(3):
                full.live[f"R{x}"] = rec(f"R{x}", x, 2 * x + 1)
            list(full._search())
            before = system.units
            system.audit()
            self.assertLess(system.units - before, 4 * full.units, name)


class Resurrection(unittest.TestCase):
    def test_a_retraction_brings_back_an_excluded_rule(self):
        rule = ("affine", (0, 3))
        rows = [rec(f"R{x}", x, 3) for x in range(4)] + [rec(f"R{x}", x, 9) for x in (5, 6, 7)]
        for name, make in stream.SYSTEMS.items():
            system = make(1)
            for r in rows:
                system.apply("add", r)
            self.assertNotIn(rule, system.report()["rules"], name)
            system.apply("retract", rows[-1])
            self.assertEqual(len(system.report()["rules"][rule]), MAX_FAULTS, name)


class NoPeeking(unittest.TestCase):
    def test_candidates_import_nothing_private(self):
        lab = Path(stream.__file__).parent
        for name in ("static.py", "stream.py"):
            for node in ast.walk(ast.parse((lab / name).read_text())):
                modules = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names] if isinstance(node, ast.Import) else []
                for module in modules:
                    if module.startswith("genesis"):
                        self.assertRegex(module, r"^genesis\.(contract|investigators)\b", name)


if __name__ == "__main__":
    unittest.main()
