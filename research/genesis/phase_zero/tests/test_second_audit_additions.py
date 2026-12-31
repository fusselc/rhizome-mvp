"""Tests written while the findings of the second audit were being fixed.

tests/test_second_audit_regressions.py was committed first, on its own, and has not been
changed since. These came afterwards, so they show less about what was known beforehand.
Every test in a class whose name starts with S was nevertheless run on 46864a7 as well,
and failed there; Controls passed there. Like that file, this one uses only names that
exist in both versions, so it can be copied onto 46864a7 next to it.
"""

import contextlib
import copy
import io
from pathlib import Path
from unittest import mock

from genesis.contract.codec import dumps, sha256
from genesis.contract.families import predict
from genesis.evaluator import score as scoring
from genesis.evaluator.__main__ import main as evaluator_main
from genesis.evaluator.score import IntegrityError
from genesis.oracle.version_space import version_space

from .test_second_audit_regressions import Files, silent


def forged_rule(packet, truth):
    """A truth file naming another rule that fits one law as well, with every offset adjusted."""
    forged = copy.deepcopy(truth)
    for law in packet["laws"]:
        hidden = forged["hidden_laws"][law["id"]]
        rows = [r for r in packet["records"] if r["law"] == law["id"]]
        injected = frozenset(r["id"] for r in rows if forged["hidden_records"][r["id"]]["injected"])
        for (family, params), misses in sorted(version_space(law["arity"], rows).items()):
            offsets = {r["id"]: r["value"] - predict(family, params, r["inputs"]) for r in rows}
            rule = {"family": family, "params": list(params)}
            moved = any(offsets[rid] != forged["hidden_records"][rid]["offset"] for rid in offsets)
            if misses == injected and all(4 <= abs(offsets[rid]) <= 11 for rid in injected) and rule != hidden["rule"] and moved:
                hidden["rule"] = rule
                for rid, offset in offsets.items():
                    forged["hidden_records"][rid]["offset"] = offset
                return forged
    raise AssertionError("dev seed 1 should offer an alternative rule")


class Controls(Files):
    def test_the_forged_rule_is_consistent_and_the_hash_exposes_it(self):
        """As before this pass: the consistency checks alone cannot tell, the commitment can."""
        forged = dumps(forged_rule(self.packet, self.truth))
        self.assertNotEqual(forged, dumps(self.truth))
        scoring.check_truth(self.raw, forged)
        with self.assertRaisesRegex(IntegrityError, "committed"):
            scoring.check_truth(self.raw, forged, sha256(dumps(self.truth)))


class S1Regeneration(Files):
    def test_a_forged_rule_that_fits_is_refused_without_any_hash(self):
        """The generator would not have drawn that rule from this seed, and scoring now asks it."""
        forged = dumps(forged_rule(self.packet, self.truth))
        with self.assertRaises(IntegrityError) as caught:
            scoring.score_all(self.raw, forged, silent(self.packet))
        self.assertNotIn("unexpected", str(caught.exception))
        self.assertNotIn("committed", str(caught.exception))


class S2Unforeseen(Files):
    def test_an_error_nobody_foresaw_is_labelled_as_one_whatever_its_type(self):
        """ValueError used to pass for an ordinary refusal, which hid defects in the checks."""
        for error in (ValueError("planted"), TypeError("planted"), RecursionError("planted")):
            with self.subTest(type(error).__name__), mock.patch("genesis.private.truth._check_content", side_effect=error):
                with self.assertRaisesRegex(IntegrityError, f"unexpected {type(error).__name__}: planted"):
                    scoring.check_truth(self.raw, dumps(self.truth))

    def test_a_report_that_cannot_be_finished_is_removed(self):
        """Scores without the run they came from must not be left behind looking complete."""
        folder = self.write()
        argv = ["--packet", str(folder / "packet.json"), "--truth", str(folder / "truth.json"),
                "--answers-dir", str(folder / "answers"), "--report-dir", str(folder / "report")]  # fmt: skip
        real = Path.write_bytes

        def disk_full(path, data):
            if path.name == "runtime.json":
                raise OSError(28, "No space left on device")
            return real(path, data)

        stderr = io.StringIO()
        with mock.patch.object(Path, "write_bytes", disk_full), contextlib.redirect_stderr(stderr):
            code = evaluator_main(argv)
        self.assertEqual(code, 2)
        self.assertIn("integrity check failed", stderr.getvalue())
        self.assertNotIn("unexpected", stderr.getvalue())
        self.assertFalse((folder / "report").exists())
