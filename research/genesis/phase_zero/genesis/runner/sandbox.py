"""Runs one investigator in the kernel-enforced sandbox. Fails closed: no fallback mode."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
LAUNCHER = Path(__file__).resolve().parent / "launcher.py"

# One budget for all systems. Work units are a second, deterministic budget in the packet.
LIMITS = {
    "cpu_seconds": 60,
    "wall_seconds": 120,
    "memory_bytes": 512 * 1024 * 1024,
    "stdout_bytes": 4 * 1024 * 1024,
    "stderr_bytes": 64 * 1024,
}


class IsolationError(RuntimeError):
    """The sandbox could not be established, so nothing was run."""


def investigator_files():
    """The only project files an investigator can see: public contract and the four systems."""
    files = {"genesis/__init__.py": ""}
    for part in ("contract", "investigators"):
        for path in sorted((PACKAGE / part).glob("*.py")):
            files[f"genesis/{part}/{path.name}"] = path.read_text("utf-8")
    return files


def _drain(stream, limit, sink, on_overflow):
    total = 0
    while chunk := stream.read1(65536):
        total += len(chunk)
        if total > limit:
            on_overflow()
            break
        sink.append(chunk)


def run_isolated(packet_bytes, module, argv, files, limits=LIMITS):
    """Run `python -m module *argv` in the sandbox with packet_bytes on stdin.

    Returns a dict with outcome, stdout, stderr and resource use. Outcome is one of
    ok, crashed, killed, timeout, output_limit. Raises IsolationError if any isolation
    layer is unavailable.
    """
    if sys.platform != "linux":
        raise IsolationError("isolation needs Linux namespaces; on Windows run this inside WSL2")
    with tempfile.TemporaryDirectory(prefix="genesis-root-") as root:
        read_fd, write_fd = os.pipe()
        spec = {
            "root": os.path.realpath(root),
            "files": files,
            "module": module,
            "argv": list(argv),
            "limits": {k: limits[k] for k in ("cpu_seconds", "memory_bytes")},
            "status_fd": write_fd,
        }
        started = time.monotonic()
        try:
            proc = subprocess.Popen(
                [sys.executable, "-I", str(LAUNCHER), json.dumps(spec)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                pass_fds=(write_fd,),
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                cwd="/",
                start_new_session=True,
            )
        finally:
            os.close(write_fd)

        stopped = []

        def stop(reason):
            stopped.append(reason)
            proc.kill()  # the investigator dies with its parent (PDEATHSIG)

        def feed():
            try:
                with proc.stdin:
                    proc.stdin.write(packet_bytes)
            except OSError:
                pass  # investigator exited without reading everything

        out, err = [], []
        threads = [
            threading.Thread(target=feed, daemon=True),
            threading.Thread(target=_drain, args=(proc.stdout, limits["stdout_bytes"], out, lambda: stop("output_limit")), daemon=True),
            threading.Thread(target=_drain, args=(proc.stderr, limits["stderr_bytes"], err, lambda: stop("output_limit")), daemon=True),
        ]
        for thread in threads:
            thread.start()
        try:
            proc.wait(limits["wall_seconds"])
        except subprocess.TimeoutExpired:
            stop("timeout")
            proc.wait()
        for thread in threads:
            thread.join(10)
        wall_ms = round((time.monotonic() - started) * 1000)
        with os.fdopen(read_fd, "rb") as handle:
            status = {}
            for line in handle.read().splitlines():
                status.update(json.loads(line))
        for stream in (proc.stdout, proc.stderr):
            stream.close()

    if "setup_error" in status or not status.get("ready"):
        detail = status.get("setup_error") or b"".join(err).decode("utf-8", "replace") or "no status"
        raise IsolationError(f"sandbox setup failed: {detail}")
    code = status.get("exit")
    if stopped:
        outcome = stopped[0]
    elif code == 0:
        outcome = "ok"
    else:
        outcome = "killed" if code is None or code < 0 else "crashed"
    return {
        "outcome": outcome,
        "exit": code,
        "stdout": b"".join(out),
        "stderr": b"".join(err),
        "wall_ms": wall_ms,
        "cpu_ms": status.get("cpu_ms"),
        "max_rss_kib": status.get("max_rss_kib"),
    }
