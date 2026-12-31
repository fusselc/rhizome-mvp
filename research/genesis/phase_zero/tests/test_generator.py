import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from genesis.contract.codec import ContractError, dumps, loads, sha256
from genesis.contract.packet import MAX_FAULTS
from genesis.generator.drbg import DRBG
from genesis.generator.space import rule_space
from genesis.generator.world import _make_law, generate
from genesis.oracle.version_space import analyse_law
from genesis.private.config import BASELINE, PROFILES, make_config, validate_config
from genesis.private.truth import FAULT_GAP

from .support import ROOT, child_env, dev_world

# Any change to generation changes these. Update them only on purpose, with a schema note.
GOLDEN_PACKET = "6a09e2a9fcfb41e39c4caf8925db6fc426560d537a56fa864bf5d4ea4ad2657b"
GOLDEN_TRUTH = "fd89b8b182f17482b3a0468fc31707058279f7b2517b3820396fa78e1cda27ba"


def run_generator(*args, hash_seed="0"):
    return subprocess.run(
        [sys.executable, "-m", "genesis.generator", *map(str, args)],
        env=child_env(PYTHONHASHSEED=hash_seed),
        capture_output=True,
        text=True,
    )


class Determinism(unittest.TestCase):
    def test_golden_bytes_for_public_dev_seed(self):
        packet, truth = dev_world(1)
        self.assertEqual(sha256(dumps(packet)), GOLDEN_PACKET)
        self.assertEqual(sha256(dumps(truth)), GOLDEN_TRUTH)

    def test_same_seed_twice_and_across_processes(self):
        self.assertEqual(dumps(generate("dev:3")), dumps(dev_world(3)))
        with tempfile.TemporaryDirectory() as tmp:
            for hash_seed in ("1", "2"):
                base = Path(tmp, hash_seed)
                done = run_generator("--dev-seed", 1, "--public-dir", base / "pub", "--private-dir", base / "priv", hash_seed=hash_seed)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(sha256((base / "pub/packet.json").read_bytes()), GOLDEN_PACKET)
                self.assertEqual(sha256((base / "priv/truth.json").read_bytes()), GOLDEN_TRUTH)

    def test_different_seeds_differ(self):
        self.assertEqual(len({sha256(dumps(dev_world(n)[0])) for n in range(1, 5)}), 4)

    def test_allowance_changes_only_the_limits(self):
        low, high = generate("dev:1", make_config("inference-10"))[0], dev_world(1)[0]
        self.assertEqual(low["limits"]["inference"], high["limits"]["inference"] // 10)
        self.assertEqual(low["limits"]["traversal"], high["limits"]["traversal"])
        self.assertEqual({**low, "limits": 0}, {**high, "limits": 0})


class WorldInvariants(unittest.TestCase):
    def test_noise_faults_and_openness_are_separate(self):
        for n in range(1, 7):
            packet, truth = dev_world(n)
            tolerance = {r["id"]: r["tolerance"] for r in packet["records"]}
            law_of = {r["id"]: r["law"] for r in packet["records"]}
            faults = dict.fromkeys(truth["hidden_laws"], 0)
            for rid, hidden in truth["hidden_records"].items():
                size = abs(hidden["offset"])
                if hidden["injected"]:
                    faults[law_of[rid]] += 1
                    self.assertTrue(FAULT_GAP[0] <= size <= FAULT_GAP[1])
                    self.assertGreater(size, 3 * tolerance[rid])
                else:
                    self.assertLessEqual(size, tolerance[rid])
            for law_id, hidden in truth["hidden_laws"].items():
                self.assertEqual(faults[law_id], hidden["faults"])
                self.assertLessEqual(faults[law_id], MAX_FAULTS)

    def test_shapes_and_category_shares_vary(self):
        records, inputs, faults, statuses = set(), set(), set(), set()
        for n in range(1, 7):
            packet, truth = dev_world(n)
            for law in packet["laws"]:
                rows = [r for r in packet["records"] if r["law"] == law["id"]]
                records.add(len(rows))
                inputs.add(len({tuple(r["inputs"]) for r in rows}))
            faults.add(sum(h["faults"] for h in truth["hidden_laws"].values()))
            statuses.add(sum(law["status"] == "determined" for law in truth["reference"]["laws"].values()))
        for seen in (records, inputs, faults, statuses):
            self.assertGreater(len(seen), 2)

    def test_claim_chains_are_multi_hop(self):
        packet, truth = dev_world(1)
        parents = {c["id"]: c["derived_from"] for c in packet["claims"]}

        def depth(ref):
            return 0 if ref not in parents else 1 + max(map(depth, parents[ref]))

        depths = {depth(q) for q in packet["queries"]}
        self.assertEqual(depths, {2, 3, 4})
        self.assertTrue(all(len(c["sources"]) >= 1 for c in truth["reference"]["claims"].values()))

    def test_every_non_reading_claim_is_queried(self):
        packet = dev_world(2)[0]
        self.assertEqual(packet["queries"], sorted(c["id"] for c in packet["claims"] if c["op"] != "reading"))


class PublicPacketHygiene(unittest.TestCase):
    def test_no_private_material_in_public_bytes(self):
        for n in range(1, 5):
            packet, truth = dev_world(n)
            text = dumps(packet).decode()
            self.assertNotIn(truth["canary"], text)
            self.assertNotIn(truth["seed"], text)
            for word in ("injected", "category", "canary", "hidden", "truth", "seed", "clear", "attempts"):
                self.assertNotIn(word, text)

    def test_only_values_depend_on_the_status(self):
        """The central design claim: flip every law's status and nothing public moves but values.

        Same seed, same designs, once with all laws determined and once with all open.
        """
        worlds = {}
        for name, share in (("determined", [0, 0]), ("underdetermined", [100, 100])):
            packet, truth = generate("dev:3", make_config(open_percent=share))
            self.assertEqual({law["status"] for law in truth["reference"]["laws"].values()}, {name})
            for item in packet["records"] + packet["claims"]:
                del item["value"]
            worlds[name] = packet
        self.assertEqual(worlds["determined"], worlds["underdetermined"])

    def test_record_position_carries_no_fault_signal(self):
        """Mean position of faults over many worlds should sit near the middle."""
        positions = []
        for n in range(1, 13):
            hidden = dev_world(n)[1]["hidden_records"]
            positions += [int(rid[1:]) / len(hidden) for rid, t in hidden.items() if t["injected"]]
        mean = sum(positions) / len(positions)
        four_sigma = 4 * (1 / 12 / len(positions)) ** 0.5
        self.assertLess(abs(mean - 0.5), four_sigma)


class Difficulty(unittest.TestCase):
    def test_every_profile_can_make_every_family(self):
        """A profile that cannot would fail only on some seeds, which would bias results."""
        shapes = {}
        for name in PROFILES:
            config = make_config(name)
            key = tuple(str(config[k]) for k in ("families", "records", "inputs", "noisy_percent"))
            shapes.setdefault(key, []).append(name)
        for names in shapes.values():
            config = make_config(names[0])
            for family in config["families"]:
                for wants_open in (True, False):
                    with self.subTest(profiles=names, family=family, wants_open=wants_open):
                        law = _make_law(DRBG(f"dev:1|{names[0]}|{family}"), family, wants_open, 50, config)
                        self.assertEqual(law["hidden"]["rule"]["family"], family)

    def test_profiles_change_what_they_say(self):
        self.assertEqual(make_config(), BASELINE)
        chains = {}
        for name in ("chains-flat", "chains-deep", "chains-wide"):
            packet, truth = generate("dev:1", make_config(name))
            self.assertEqual(truth["config"], make_config(name))
            chains[name] = packet["claims"]
        parents = {name: {c["id"]: c["derived_from"] for c in claims} for name, claims in chains.items()}

        def depth(links, ref):
            return 0 if ref not in links else 1 + max(depth(links, p) for p in links[ref])

        deepest = {name: max(depth(links, ref) for ref in links) for name, links in parents.items()}
        self.assertEqual((deepest["chains-flat"], deepest["chains-deep"]), (2, 7))
        wide = [len(c["derived_from"]) for c in chains["chains-wide"] if c["op"] not in ("reading", "difference")]
        self.assertGreaterEqual(min(wide), 4)

    def test_config_is_checked(self):
        for change in ({"families": ["cubic"]}, {"families": []}, {"records": [9, 8]}, {"noisy_percent": 101},
                       {"layers": []}, {"open_percent": [0, 1, 2]}, {"traversal_percent": -1}, {"extra": 1}):  # fmt: skip
            with self.subTest(change), self.assertRaises(ContractError):
                validate_config({**BASELINE, **change})

    def test_fast_status_check_agrees_with_the_oracle(self):
        """The generator's bitset shortcut against the plain enumeration, near the boundary."""
        rng = DRBG("dev:1|fast-check")
        config = make_config()
        seen = set()
        for i in range(24):
            family = config["families"][i % 6]
            law = _make_law(rng.fork(str(i)), family, bool(i // 6 % 2), 50, config)
            rows = [{**r, "id": f"R{n:03d}"} for n, r in enumerate(law["rows"])]
            fast = rule_space(law["arity"], tuple(config["families"])).is_determined(
                [(tuple(r["inputs"]), r["value"], r["tolerance"]) for r in rows]
            )
            slow = analyse_law(law["arity"], rows)[1]["status"] == "determined"
            self.assertEqual(fast, slow)
            seen.add(fast)
        self.assertEqual(seen, {True, False})


class CommandLine(unittest.TestCase):
    def test_private_mode_with_a_published_synthetic_seed(self):
        """Exercises the private code path without drawing a real private seed."""
        synthetic = "0123456789abcdef" * 4  # published here, so this world is a test fixture
        with tempfile.TemporaryDirectory() as tmp:
            if any((p / ".git").exists() for p in Path(tmp).resolve().parents):
                self.skipTest("the temporary directory is inside a git worktree, where private worlds are refused")
            Path(tmp, "seed.txt").write_text(synthetic + "\n", "ascii")
            code = (
                "import secrets, sys\n"
                f"def fixed(n):\n    assert n == 32\n    return {synthetic!r}\n"
                "secrets.token_hex = fixed\n"
                "from genesis.generator.__main__ import main\n"
                "sys.exit(main(sys.argv[1:]))\n"
            )
            made = {}
            for name, start in (
                ("drawn", ["-c", code, "--private"]),
                ("rebuilt", ["-m", "genesis.generator", "--seed-file", str(Path(tmp, "seed.txt"))]),
            ):
                base = Path(tmp, name)
                args = [*start, "--public-dir", str(base / "pub"), "--private-dir", str(base / "priv")]
                done = subprocess.run([sys.executable, *args], env=child_env(), capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertNotIn(synthetic, done.stdout + done.stderr)
                self.assertNotIn(synthetic.encode(), (base / "pub/packet.json").read_bytes())
                made[name] = (base / "priv/truth.json").read_bytes()
                self.assertEqual(loads(made[name])["seed"], f"private:{synthetic}")
                if sys.platform == "linux":
                    self.assertEqual((base / "priv/truth.json").stat().st_mode & 0o777, 0o600)
            self.assertEqual(made["drawn"], made["rebuilt"])

    def test_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp, "repo")
            (repo / ".git").mkdir(parents=True)
            cases = {
                "same directory": ["--dev-seed", 1, "--public-dir", tmp, "--private-dir", tmp],
                "truth inside public": ["--dev-seed", 1, "--public-dir", tmp, "--private-dir", Path(tmp, "x")],
                "private world in a repository": ["--private", "--public-dir", Path(tmp, "p"), "--private-dir", repo / "x"],
            }
            for name, args in cases.items():
                with self.subTest(name):
                    self.assertEqual(run_generator(*args).returncode, 2)
            args = ["--dev-seed", 1, "--public-dir", Path(tmp, "o1"), "--private-dir", Path(tmp, "o2")]
            self.assertEqual(run_generator(*args).returncode, 0)
            self.assertEqual(run_generator(*args).returncode, 2, "must not overwrite a world")


class SourceRules(unittest.TestCase):
    """Static check of what each part may import. A second line behind the sandbox."""

    ALLOWED = {
        "contract": {"hashlib", "json", "re", "itertools", "contract"},
        "investigators": {"sys", "heapq", "collections", "itertools", "contract", "investigators"},
        "oracle": {"contract", "oracle"},
        "generator": {"argparse", "functools", "hashlib", "os", "re", "secrets", "sys", "pathlib", "contract", "oracle", "generator", "private"},
        "private": {"contextlib", "re", "contract", "oracle", "private"},
        # The evaluator may run the generator, to rebuild a world from the seed in its truth file.
        "evaluator": {
            "argparse", "functools", "platform", "re", "shutil", "sys", "pathlib",
            "contract", "oracle", "evaluator", "generator", "private", "runner",
        },
        "runner": {
            "argparse", "json", "os", "subprocess", "sys", "tempfile", "threading", "time", "pathlib", "contract", "runner",
            "ctypes", "platform", "resource", "shutil", "signal", "struct", "sysconfig",
        },
    }

    @staticmethod
    def imports(part, path):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Import):
                yield from (a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0:
                    yield node.module.split(".")[0]
                elif node.level == 1:
                    yield part
                else:
                    yield node.module.split(".")[0]

    def test_imports(self):
        for part, allowed in self.ALLOWED.items():
            files = list((ROOT / "genesis" / part).glob("*.py"))
            self.assertTrue(files)
            for path in files:
                extra = set(self.imports(part, path)) - allowed
                self.assertFalse(extra, f"{part}/{path.name} imports {extra}")


if __name__ == "__main__":
    unittest.main()
