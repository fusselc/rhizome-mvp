"""Do the tests notice when the harness is broken? python -m tests.mutants

Copies the project to a temporary directory, breaks one thing at a time and requires the
named tests to fail. Then it removes the system-call filter alone and checks that the
network and filesystem layers underneath still hold by themselves.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .support import ROOT, child_env

LAUNCHER, SCORER = "genesis/runner/launcher.py", "genesis/evaluator/score.py"
MANIFEST, TRUTH = "genesis/evaluator/manifest.py", "genesis/private/truth.py"
GRAPH, WORLD = "genesis/investigators/graph_core.py", "genesis/generator/world.py"
AUDIT = "tests.test_audit_regressions"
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


def main():
    linux = sys.platform == "linux"
    failures = 0

    def report(ok, text):
        nonlocal failures
        failures += not ok
        print(("ok    " if ok else "FAIL  ") + text, flush=True)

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
