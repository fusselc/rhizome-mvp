"""Do the tests notice when the harness is broken? python -m tests.mutants

Copies the project to a temporary directory, breaks one thing at a time and requires the
named tests to fail. Then it removes the system-call filter alone and checks that the
network and filesystem layers underneath still hold by themselves.

A failure only counts if the named tests exist: a name that matches nothing fails too, and
would pass for a detection. The names are therefore resolved first. That the same tests
pass on the unbroken project is shown by the ordinary test run, not here.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .support import ROOT, child_env

LAUNCHER, SCORER = "genesis/runner/launcher.py", "genesis/evaluator/score.py"
MANIFEST, TRUTH = "genesis/evaluator/manifest.py", "genesis/private/truth.py"
GRAPH, WORLD = "genesis/investigators/graph_core.py", "genesis/generator/world.py"
REBUILD, EVALUATOR = "genesis/evaluator/regenerate.py", "genesis/evaluator/__main__.py"
CONFLICT, REPORTS = "genesis/investigators/table_conflict.py", "genesis/characterize.py"
AUDIT = "tests.test_audit_regressions"
SECOND, ADDED = "tests.test_second_audit_regressions", "tests.test_second_audit_additions"
NO_FILTER = (LAUNCHER, "    drop_capabilities()\n    install_seccomp()\n", "    drop_capabilities()\n")
NO_NETNS = (LAUNCHER, "CLONE_NEWUSER | CLONE_NEWNS | CLONE_NEWNET |", "CLONE_NEWUSER | CLONE_NEWNS |")

# name -> (edit, tests that must fail, needs Linux)
MUTANTS = {
    "system-call filter removed": (NO_FILTER, "tests.test_isolation.Sandbox", True),
    "host filesystem left attached": (
        (LAUNCHER, '    check(libc.umount2(b"/old", MNT_DETACH), "detach host filesystem")\n    os.rmdir("/old")\n', ""),
        "tests.test_isolation.Sandbox",
        True,
    ),
    "sandbox root left writable": (
        (LAUNCHER, '    mount(None, "/", None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV)\n', ""),
        "tests.test_isolation.Sandbox",
        True,
    ),
    "capabilities kept": (
        (LAUNCHER, "    for cap in range(64):", "    for cap in range(0):"),
        "tests.test_isolation.Sandbox",
        True,
    ),
    "memory limit removed": (
        (LAUNCHER, '    limit(resource.RLIMIT_AS, limits["memory_bytes"])\n', ""),
        "tests.test_isolation.Limits",
        True,
    ),
    "CPU limit removed": (
        (LAUNCHER, '    limit(resource.RLIMIT_CPU, limits["cpu_seconds"])\n', ""),
        "tests.test_isolation.Limits.test_cpu",
        True,
    ),
    "oracle code staged for investigators": (
        ("genesis/runner/staging.py", '("contract", "investigators")', '("contract", "investigators", "oracle")'),
        "tests.test_isolation.Sandbox",
        True,
    ),
    "oracle fault bound off by one": (
        ("genesis/oracle/version_space.py", "if misses > max_faults", "if misses >= max_faults"),
        "tests.test_oracle",
        False,
    ),
    "overclaims rewarded": (
        (SCORER, 'verdict = "overclaimed"', 'verdict = "correct"'),
        "tests.test_scorer",
        False,
    ),
    "equivalent rules rejected": (
        (SCORER, 'return signature(rule["family"], rule["params"]) == signature(other["family"], other["params"])',
         "return rule == other"),
        "tests.test_scorer",
        False,
    ),
    "witnesses not checked": ((SCORER, "if admissible and not", "if not"), "tests.test_scorer", False),
    "broken chains accepted": (
        (SCORER, "and all(b in parents.get(a, ()) for a, b in zip(chain, chain[1:]))", ""),
        "tests.test_scorer",
        False,
    ),
    "leaks ignored": (
        (SCORER, "if any(s in answer_bytes or s in stderr for s in secrets)", "if False"),
        "tests.test_scorer",
        False,
    ),
    "noise larger than stated": (
        (WORLD, "rng.between(-tolerance, tolerance)", "rng.between(-tolerance - 1, tolerance)"),
        "tests.test_generator.WorldInvariants",
        False,
    ),
    "shared solver off by one": (
        ("genesis/investigators/common.py", "min(hi - base, p_hi) + 1)", "min(hi - base, p_hi))"),
        "tests.test_investigators",
        False,
    ),
    "work limit ignored": (
        ("genesis/investigators/common.py", "if self.used + units > self.limit", "if False"),
        "tests.test_investigators.CountersAreHonest",
        False,
    ),
    # The findings of the audit of 01173ca, put back one at a time.
    "missing systems accepted": (
        (MANIFEST, '        _keys(run["systems"], SYSTEMS, "run.systems")\n', ""),
        "tests.test_scorer.RunManifest",
        False,
    ),
    "per-system packet hash ignored": (
        (MANIFEST, 'require(entry["stdin_sha256"] == packet_hash,', "require(True,"),
        f"{AUDIT}.F1IncompleteExperiment",
        False,
    ),
    "code and limits not bound": (
        (MANIFEST, "if run[key] != expected:", "if False:"),
        f"{AUDIT}.F1IncompleteExperiment",
        False,
    ),
    "hidden values not checked": (
        (TRUTH, "        _check_content(packet, truth)\n", ""),
        "tests.test_scorer.TruthIntegrity",
        False,
    ),
    "hidden laws may be missing": (
        (TRUTH, '    _keys(truth["hidden_laws"], [law["id"] for law in packet["laws"]], "hidden_laws")\n', ""),
        "tests.test_scorer.TruthIntegrity",
        False,
    ),
    "commitment ignored": (
        (TRUTH, "if commitment is not None and sha256(truth_bytes) != commitment:", "if False:"),
        "tests.test_scorer.TruthIntegrity",
        False,
    ),
    "over-budget answers accepted": (
        (SCORER, "            if over:\n", "            if False:\n"),
        f"{AUDIT}.F3WorkAllowance",
        False,
    ),
    "invalid reported as abstention": (
        (SCORER, '"invalid" if problem else "abstained"', '"abstained"'),
        "tests.test_scorer.BadOutput",
        False,
    ),
    "design depends on the status": (
        (WORLD, "candidate = _design(rng, arity, faults, config) if fresh",
         'candidate = _design(rng, arity, faults, {**config, "inputs": [3, 5]} if wants_open else config) if fresh'),
        "tests.test_generator.PublicPacketHygiene",
        False,
    ),
    "path weights ignore the evidence": (
        (GRAPH, "worst = max(worst, visit(parent))", "visit(parent)"),
        f"{AUDIT}.F6Tracing",
        False,
    ),
    "links followed for free": (
        (GRAPH, "            for ref in parents[node]:\n                meter.charge()\n", "            for ref in parents[node]:\n"),
        "tests.test_investigators.CountersAreHonest",
        False,
    ),
    "shuffle does nothing": (
        ("genesis/investigators/rhizome_shuffled.py", "zip(typed_weights(edges), order)",
         "zip(typed_weights(edges), range(len(edges)))"),
        "tests.test_investigators.MechanismIsolation",
        False,
    ),
    "tension constant tuned": (
        ("genesis/investigators/rhizome.py", "CONTESTS, REFINES = 90, 10", "CONTESTS, REFINES = 95, 10"),
        "tests.test_investigators.MechanismIsolation",
        False,
    ),
    # The findings of the audit of 46864a7, put back one at a time.
    "settings not held against the packet": (
        (TRUTH, "        _check_settings(packet, truth, reference)\n", ""),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "record counts not held against the settings": (
        (TRUTH, "require(few <= len(mine) <= many,", "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "distinct inputs not held against the settings": (
        (TRUTH, "require(min(narrow, len(mine)) <= distinct <= wide,", "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "evidence layers not held against the settings": (
        (TRUTH, 'require(sizes == config["layers"],', "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "fan-in not held against the settings": (
        (TRUTH, "require(low <= len(refs) <= high,", "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "noise allowed where the settings rule it out": (
        (TRUTH, 'require(config["noisy_percent"] > 0 or tolerances == {0},', "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "faults allowed where the settings rule them out": (
        (TRUTH, 'require(config["fault_percent"][1] > 0 or faults == {0},', "require(True,"),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "a chance held to its observed share": (
        (TRUTH, 'require(config["noisy_percent"] > 0 or tolerances == {0},', 'require(config["noisy_percent"] > 60 or tolerances == {0},'),
        f"{SECOND}.Controls",
        False,
    ),
    "world not rebuilt from its seed": (
        (SCORER, "    check_regeneration(packet_bytes, truth_bytes, truth)\n", ""),
        f"{SECOND}.S1SettingsIntegrity",
        False,
    ),
    "rebuilt truth not compared": (
        (REBUILD, "if truth_again != truth_bytes:", "if False:"),
        f"{ADDED}.S1Regeneration",
        False,
    ),
    "rebuilding searches past the recorded stop": (
        (WORLD, "range(min(stop, MAX_DESIGNS))", "range(MAX_DESIGNS)"),
        f"{SECOND}.S1SettingsIntegrity.test_rebuilding_stops_where_the_recorded_search_stopped",
        False,
    ),
    "confirmatory mode without a note of the commitment": (
        (SCORER, 'if mode == "confirmatory" and not noted:', "if False:"),
        f"{SECOND}.S1Commitment",
        False,
    ),
    "confirmatory mode on a public seed": (
        (SCORER, 'if mode == "confirmatory" and truth["seed"].startswith("dev:"):', "if False:"),
        f"{SECOND}.S1PublicSeeds",
        False,
    ),
    "family names not checked for type": (
        ("genesis/private/config.py", "all(isinstance(f, str) and f in FAMILIES for f in families)", "all(f in FAMILIES for f in families)"),
        f"{SECOND}.S2ErrorHandling",
        False,
    ),
    "unforeseen errors escape the checks": (
        (TRUTH, '    except Exception as exc:\n        raise IntegrityError(f"unexpected {type(exc).__name__}: {exc}") from exc\n', ""),
        f"{SECOND}.S2FailClosed",
        False,
    ),
    "unforeseen errors escape the evaluator": (
        (EVALUATOR, "        with refusing():\n            if args.report_dir.exists():", "        if True:\n            if args.report_dir.exists():"),
        f"{SECOND}.S2FailClosed",
        False,
    ),
    "any ValueError passes for a foreseen refusal": (
        (TRUTH, "    except (ContractError, OSError) as exc:", "    except (ContractError, ValueError, OSError) as exc:"),
        f"{ADDED}.S2Unforeseen",
        False,
    ),
    "half a report left behind": (
        (EVALUATOR, "                shutil.rmtree(args.report_dir, ignore_errors=True)  # half a report is worse than none\n", ""),
        f"{ADDED}.S2Unforeseen",
        False,
    ),
    "records drop part of a run": (
        (REPORTS, 'RECORDED = ("outcome", "exit", "answer_sha256", "stderr_sha256", "stdin_sha256")', 'RECORDED = ("outcome", "exit", "answer_sha256")'),
        f"{SECOND}.S3Records",
        False,
    ),
    "measurements mixed into the records": (
        (REPORTS, '"systems": {name: {key: entry[key] for key in RECORDED} for name, entry in manifest["systems"].items()},',
         '"systems": manifest["systems"],'),
        f"{SECOND}.S3Records",
        False,
    ),
    "totals not checked against the records": (
        (REPORTS, "        if (folder / name).read_bytes() != expected:", "        if False:"),
        "tests.test_reports.Records",
        False,
    ),
    "measurements of other runs accepted": (
        (REPORTS, '        if runs != [(r["profile"], r["seed"], sorted(r["run"]["systems"])) for r in records]:', "        if False:"),
        "tests.test_reports.Records",
        False,
    ),
    "totals count a world twice": (
        (REPORTS, "        if world in seen:", "        if False:"),
        "tests.test_reports.Records",
        False,
    ),
    "conflict table searches in id order": (
        (CONFLICT, "key=lambda law_id: (-clashes[law_id], law_id)", "key=lambda law_id: law_id"),
        f"{SECOND}.S4ConventionalBaseline",
        False,
    ),
    "conflict table compares rows for free": (
        (CONFLICT, "                    meter.charge()\n", ""),
        "tests.test_investigators.ConflictTable",
        False,
    ),
    "conflict table compares before it traces": (
        (CONFLICT, "    chains = trace_queries(packet, _tracer(packet), work.traversal)\n    clashes = clash_counts(packet, work.traversal)\n",
         "    clashes = clash_counts(packet, work.traversal)\n    chains = trace_queries(packet, _tracer(packet), work.traversal)\n"),
        f"{SECOND}.S4ConventionalBaseline",
        False,
    ),
    "conflict table takes noise for a clash": (
        (CONFLICT, '> first["tolerance"] + second["tolerance"]', "> 0"),
        "tests.test_investigators.ConflictTable",
        False,
    ),
    "an investigator changed after the committed records were made": (
        (CONFLICT, "key=lambda law_id: (-clashes[law_id], law_id)", "key=lambda law_id: law_id"),
        "tests.test_reports.CommittedReports",
        False,
    ),
}  # fmt: skip

LAYER_CHECK = """
import json, socket, sys
from genesis.runner.sandbox import run_isolated
from tests.test_isolation import PROBE
server = socket.create_server(("127.0.0.1", 0))
secret = sys.argv[1]
got = run_isolated(b"", "probe", [secret, str(server.getsockname()[1]), "/"], {"probe.py": PROBE})
print(got["stdout"].decode())
"""


def broken_copy(folder, *edits):
    copy = Path(folder, "copy")
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__"))
    for name, old, new in edits:
        path = copy / name
        text = path.read_text("utf-8")
        if text.count(old) != 1:
            raise SystemExit(f"stale mutant: {old!r} occurs {text.count(old)} times in {name}")
        path.write_text(text.replace(old, new), "utf-8", newline="\n")
    return copy


def run_in(copy, *args):
    env = child_env(PYTHONPATH=str(copy))
    return subprocess.run([sys.executable, *args], cwd=copy, env=env, capture_output=True, text=True)


def attack_without_filter(*edits):
    with tempfile.TemporaryDirectory() as tmp:
        secret = Path(tmp, "truth.json")
        secret.write_text("CANARY-7f3a")
        done = run_in(broken_copy(tmp, NO_FILTER, *edits), "-c", LAYER_CHECK, str(secret))
        return json.loads(done.stdout)


def missing_tests():
    """Test names in MUTANTS that resolve to nothing."""
    missing = []
    for tests in sorted({tests for _, tests, _ in MUTANTS.values()}):
        loader = unittest.TestLoader()
        if loader.loadTestsFromName(tests).countTestCases() == 0 or loader.errors:
            missing.append(tests)
    return missing


def main():
    linux = sys.platform == "linux"
    failures = 0

    def report(ok, text):
        nonlocal failures
        failures += not ok
        print(("ok    " if ok else "FAIL  ") + text, flush=True)

    if missing := missing_tests():
        raise SystemExit(f"stale mutants: no such tests: {missing}")
    for name, (edit, tests, needs_linux) in MUTANTS.items():
        if needs_linux and not linux:
            print(f"skip  {name} (needs Linux)")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            done = run_in(broken_copy(tmp, edit), "-m", "unittest", "-f", tests)
        report(done.returncode != 0 and "Ran " in done.stderr, f"caught: {name}")
    if linux:
        got = attack_without_filter()
        for attack in ("read_truth", "read_truth_relative", "hunt_canary", "tcp_loopback", "write_code"):
            report(not got[attack]["ok"], f"blocked without the filter: {attack} ({got[attack]['got'][:60]})")
        got = attack_without_filter(NO_NETNS)
        report(got["tcp_loopback"]["ok"], "control: without filter and network namespace, tcp_loopback succeeds")
    print("all detected" if not failures else f"{failures} not detected")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
