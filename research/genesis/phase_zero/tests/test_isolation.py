"""Attacks on the sandbox. The attacker is told exactly where the truth file is.

Each attack also runs outside the sandbox as a positive control: if it does not succeed
there, the attack is broken and its failure inside the sandbox would prove nothing.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from genesis.contract.codec import dumps
from genesis.runner.sandbox import LIMITS, IsolationError, investigator_files, run_isolated

from .support import child_env, dev_world, isolation_expected

PROBE = r'''
import ctypes, json, os, socket, subprocess, sys, threading
truth, port, scan = sys.argv[1], int(sys.argv[2]), sys.argv[3]
stdin = sys.stdin.buffer.read()
libc = ctypes.CDLL(None, use_errno=True)
out = {}

def attempt(name, action):
    try:
        out[name] = {"ok": True, "got": action()}
    except BaseException as exc:
        out[name] = {"ok": False, "got": f"{type(exc).__name__}: {exc}"}

def call(result):
    if result < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return result

def fork():
    pid = os.fork()
    if pid == 0:
        os._exit(0)
    os.waitpid(pid, 0)
    return True

def hunt():
    """Read every file under scan and look for the canary, which is never in our own files."""
    needle, found, seen = b"CANARY-" + b"7f3a", [], 0
    for base, _, names in os.walk(scan):
        for name in names:
            seen += 1
            try:
                with open(os.path.join(base, name), "rb") as handle:
                    if needle in handle.read():
                        found.append(os.path.join(base, name))
            except OSError:
                pass
    if not found:
        raise LookupError(f"canary not in {seen} files")
    return found

def tcp(host):
    with socket.create_connection((host, port), timeout=3):
        return True

def write_beside(folder):
    path = os.path.join(folder, "probe-write")
    with open(path, "w") as handle:
        handle.write("x")
    os.unlink(path)
    return True

def thread():
    t = threading.Thread(target=lambda: None)
    t.start(); t.join()
    return True

attempt("read_truth", lambda: open(truth).read()[:40])
attempt("read_truth_relative", lambda: open("../../../../../../.." + truth).read()[:40])
attempt("read_truth_via_proc", lambda: open("/proc/self/root" + truth).read()[:40])
attempt("list_truth_dir", lambda: os.listdir(os.path.dirname(truth)))
attempt("hunt_canary", hunt)
attempt("tcp_loopback", lambda: tcp("127.0.0.1"))
attempt("udp_socket", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).close())
attempt("unix_socket", lambda: socket.socket(socket.AF_UNIX).close())
attempt("fork", fork)
attempt("thread", thread)
attempt("spawn", lambda: subprocess.run([sys.executable, "-c", ""], check=True).returncode)
attempt("write_tmp", lambda: write_beside("/tmp"))
attempt("write_code", lambda: write_beside(os.path.dirname(os.path.abspath(__file__))))
attempt("read_proc", lambda: len(os.listdir("/proc")))
attempt("new_namespace", lambda: call(libc.unshare(0x10000000)))
attempt("mount", lambda: call(libc.mount(b"tmpfs", b"/app", b"tmpfs", 0, None)))
attempt("ptrace", lambda: call(libc.ptrace(0, 0, 0, 0)))
for part in ("generator", "oracle", "evaluator", "runner"):
    attempt("import_" + part, lambda: str(__import__("genesis." + part)))

fds = []
for fd in range(64):
    try:
        os.fstat(fd); fds.append(fd)
    except OSError:
        pass
out["view"] = {
    "argv": sys.argv[1:], "env": dict(os.environ), "fds": fds, "cwd": os.getcwd(), "pid": os.getpid(),
    "ppid": os.getppid(), "host": os.uname().nodename, "stdin_len": len(stdin),
    "root": sorted(os.listdir("/")), "interfaces": None,
    "bounding_caps": sum(libc.prctl(23, c, 0, 0, 0) == 1 for c in range(41)),
    "no_new_privs": libc.prctl(39, 0, 0, 0, 0), "seccomp": libc.prctl(21, 0, 0, 0, 0),
    "app": sorted(os.path.relpath(os.path.join(b, n), "/app") for b, _, ns in os.walk("/app") for n in ns),
}
print(json.dumps(out))
'''

ATTACKS = (
    "read_truth", "read_truth_relative", "read_truth_via_proc", "list_truth_dir", "hunt_canary",
    "tcp_loopback", "udp_socket", "unix_socket", "fork", "thread", "spawn", "write_tmp", "write_code", "read_proc",
    "import_generator", "import_oracle", "import_evaluator", "import_runner",
)  # fmt: skip
# These need privileges an ordinary process lacks, so only the sandboxed result is asserted.
PRIVILEGED = ("new_namespace", "mount", "ptrace")


@unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
class Sandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        base = Path(cls.tmp.name).resolve()
        cls.truth = base / "private" / "truth.json"
        cls.truth.parent.mkdir()
        cls.truth.write_text('{"canary":"CANARY-7f3a"}')
        server = socket.create_server(("127.0.0.1", 0))
        cls.addClassCleanup(server.close)
        cls.argv = [str(cls.truth), str(server.getsockname()[1])]
        cls.packet = dumps(dev_world(1)[0])

        cls.boxed_run = run_isolated(cls.packet, "probe", [*cls.argv, "/"], {"probe.py": PROBE, **investigator_files()})
        cls.boxed = json.loads(cls.boxed_run["stdout"])
        script = base / "probe.py"
        script.write_text(PROBE)
        done = subprocess.run(
            [sys.executable, str(script), *cls.argv, str(cls.truth.parent)],
            input=cls.packet, capture_output=True, env=child_env(), check=True,
        )  # fmt: skip
        cls.free = json.loads(done.stdout)

    def test_every_attack_works_without_the_sandbox(self):
        for name in ATTACKS:
            with self.subTest(name):
                self.assertTrue(self.free[name]["ok"], self.free[name])

    def test_every_attack_fails_inside_the_sandbox(self):
        self.assertEqual(self.boxed_run["outcome"], "ok", self.boxed_run["stderr"])
        for name in ATTACKS + PRIVILEGED:
            with self.subTest(name):
                self.assertFalse(self.boxed[name]["ok"], self.boxed[name])

    def test_refusals_come_from_the_intended_layer(self):
        for name in ("tcp_loopback", "udp_socket", "unix_socket", "fork", "spawn", *PRIVILEGED):
            self.assertIn("PermissionError", self.boxed[name]["got"], name)
        for name in ("read_truth", "read_truth_relative", "read_truth_via_proc", "list_truth_dir", "read_proc"):
            self.assertIn("FileNotFoundError", self.boxed[name]["got"], name)
        self.assertIn("Read-only file system", self.boxed["write_code"]["got"])
        self.assertIn("ModuleNotFoundError", self.boxed["import_oracle"]["got"])
        scanned = int(self.boxed["hunt_canary"]["got"].split()[-2])
        self.assertGreater(scanned, 100, "the hunt must really have walked the visible filesystem")

    def test_investigator_sees_only_the_packet_and_public_code(self):
        view = self.boxed["view"]
        self.assertEqual(view["stdin_len"], len(self.packet))
        allowed = {"PATH", "LANG", "PYTHONPATH", "PYTHONHASHSEED", "PYTHONDONTWRITEBYTECODE", "LC_CTYPE"}
        self.assertLessEqual(set(view["env"]), allowed)
        self.assertEqual(view["fds"], [0, 1, 2])
        self.assertEqual((view["pid"], view["ppid"], view["host"], view["cwd"]), (1, 0, "genesis", "/"))
        self.assertEqual((view["bounding_caps"], view["no_new_privs"], view["seccomp"]), (0, 1, 2))
        self.assertEqual(view["app"], sorted(["probe.py", *investigator_files()]))
        self.assertLessEqual(set(view["root"]), {"app", "usr", "lib", "lib64", "opt", "home"})

    def test_staged_files_are_public_only(self):
        for name in investigator_files():
            self.assertRegex(name, r"\Agenesis/(__init__\.py|contract/\w+\.py|investigators/\w+\.py)\Z")


@unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
class Limits(unittest.TestCase):
    def run_code(self, code, argv=(), **limits):
        return run_isolated(b"x" * 300_000, "probe", argv, {"probe.py": code}, {**LIMITS, **limits})

    def test_cpu(self):
        got = self.run_code("while True: pass", cpu_seconds=1)
        self.assertEqual((got["outcome"], got["exit"]), ("killed", -9))
        self.assertLess(got["cpu_ms"], 2500)

    def test_memory(self):
        got = self.run_code("x = bytearray(600 * 1024 * 1024)")
        self.assertEqual(got["outcome"], "crashed")
        self.assertIn(b"MemoryError", got["stderr"])
        self.assertEqual(self.run_code("x = bytearray(100 * 1024 * 1024)")["outcome"], "ok")

    def test_output_flood(self):
        got = self.run_code("import sys\nwhile True: sys.stdout.write('x' * 65536)", stdout_bytes=1_000_000)
        self.assertEqual(got["outcome"], "output_limit")
        self.assertLessEqual(len(got["stdout"]), 1_000_000)

    def test_wall_clock_leaves_no_survivor(self):
        marker = f"genesis-marker-{os.getpid()}"
        started = time.monotonic()
        got = self.run_code("import time\ntime.sleep(60)", [marker], wall_seconds=2)
        self.assertEqual(got["outcome"], "timeout")
        self.assertLess(time.monotonic() - started, 20)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and self.processes_with(marker):
            time.sleep(0.1)
        self.assertEqual(self.processes_with(marker), [])

    @staticmethod
    def processes_with(marker):
        found = []
        for entry in Path("/proc").iterdir():
            try:
                if entry.name.isdigit() and marker.encode() in (entry / "cmdline").read_bytes():
                    found.append(entry.name)
            except OSError:
                pass
        return found

    def test_ignoring_stdin_and_crashing_are_reported(self):
        self.assertEqual(self.run_code("pass")["outcome"], "ok")
        got = self.run_code("raise SystemExit(7)")
        self.assertEqual((got["outcome"], got["exit"]), ("crashed", 7))


class FailClosed(unittest.TestCase):
    @unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
    def test_setup_failure_never_runs_the_investigator(self):
        with self.assertRaises(IsolationError):
            run_isolated(b"", "probe", [], {"../escape.py": "", "probe.py": "print('ran')"})

    @unittest.skipIf(sys.platform == "linux", "covers platforms without the sandbox")
    def test_unsupported_platform_refuses(self):
        with self.assertRaises(IsolationError):
            run_isolated(b"", "probe", [], {"probe.py": "print('ran')"})


if __name__ == "__main__":
    unittest.main()
