"""Accepts a run only if it is complete, consistent and made with this code and these limits."""

from ..contract.codec import ContractError, loads, sha256
from ..contract.packet import SYSTEMS, _int, _keys
from ..private.truth import IntegrityError
from ..runner.staging import LIMITS, manifest_header

ENTRY = ("outcome", "exit", "answer_sha256", "stderr_sha256", "stdin_sha256", "wall_ms", "cpu_ms", "max_rss_kib")
FAILURES = ("crashed", "killed", "timeout", "output_limit")
SLACK_MS = 5000  # process start and stop; the kernel counts CPU time in whole seconds


def _check_entry(name, entry, packet_hash, stdout, stderr):
    def require(ok, problem):
        if not ok:
            raise IntegrityError(f"{name}: {problem}")

    _keys(entry, ENTRY, name)
    require(entry["stdin_sha256"] == packet_hash, "was given a different packet")
    require(entry["answer_sha256"] == sha256(stdout), "answer changed after the run")
    require(entry["stderr_sha256"] == sha256(stderr), "error output changed after the run")
    require(len(stdout) <= LIMITS["stdout_bytes"] and len(stderr) <= LIMITS["stderr_bytes"], "output exceeds the limit")
    outcome, code = entry["outcome"], entry["exit"]
    require(outcome == "ok" or outcome in FAILURES, "unknown outcome")
    if code is not None:
        _int(code, f"{name}.exit")
    if outcome == "ok":
        require(code == 0, "outcome does not match the exit code")
    elif outcome == "crashed":
        require(code is not None and code > 0, "outcome does not match the exit code")
    elif outcome == "killed":
        require(code is None or code < 0, "outcome does not match the exit code")
    _int(entry["wall_ms"], f"{name}.wall_ms", 0, LIMITS["wall_seconds"] * 1000 + 2 * SLACK_MS)
    # A process killed from outside may leave no usage figures. A finished one always does.
    for key, most in (("cpu_ms", LIMITS["cpu_seconds"] * 1000 + SLACK_MS), ("max_rss_kib", LIMITS["memory_bytes"] // 1024)):
        if outcome == "ok" or entry[key] is not None:
            _int(entry[key], f"{name}.{key}", 0, most)


def read_run(answers_dir, packet_bytes):
    """Return (manifest, {system: (stdout, stderr, outcome)}), or raise IntegrityError."""
    try:
        run = loads((answers_dir / "run.json").read_bytes())
        header = manifest_header(packet_bytes)
        _keys(run, (*header, "systems"), "run")
        for key, expected in header.items():
            if run[key] != expected:
                raise IntegrityError(f"run: {key} does not match this packet, code and limits")
        _keys(run["systems"], SYSTEMS, "run.systems")
        files = {"run.json"} | {f"{name}.{kind}" for name in SYSTEMS for kind in ("json", "stderr")}
        found = {path.name for path in answers_dir.iterdir()}
        if found != files:
            raise IntegrityError(f"missing or unexpected files: {sorted(found ^ files)}")
        answers = {}
        for name in SYSTEMS:
            stdout = (answers_dir / f"{name}.json").read_bytes()
            stderr = (answers_dir / f"{name}.stderr").read_bytes()
            _check_entry(name, run["systems"][name], header["packet_sha256"], stdout, stderr)
            answers[name] = (stdout, stderr, run["systems"][name]["outcome"])
    except (ContractError, OSError) as exc:
        raise IntegrityError(str(exc)) from exc
    return run, answers
