import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from genesis.contract.codec import dumps, loads, sha256
from genesis.contract.packet import MAX_FAULTS
from genesis.generator.world import FAULT_GAP, RECORDS_PER_LAW, generate

from .support import ROOT, child_env, dev_world

# Any change to generation changes these. Update them only on purpose, with a schema note.
GOLDEN_PACKET = "79d5fd93a41485bfe55746af2933dc6c1aeebb50d3a72334a5358265d9fe7975"
GOLDEN_TRUTH = "eca7281de182c46cd6a6963eb903e5ed702a8156ade9018e47127158c06f19ef"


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

    def test_work_percent_changes_only_the_limit(self):
        low, high = generate("dev:1", 1)[0], dev_world(1)[0]
        self.assertLess(low["limits"]["work_units"], high["limits"]["work_units"])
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
            seen = {}
            for law_id, hidden in truth["hidden_laws"].items():
                category = hidden["category"]
                seen[category] = seen.get(category, 0) + 1
                self.assertEqual(faults[law_id] > 0, "fault" in category)
                self.assertLessEqual(faults[law_id], MAX_FAULTS)
                status = truth["reference"]["laws"][law_id]["status"]
                self.assertEqual(status, "determined" if category.startswith("clear") else "underdetermined")
            self.assertEqual(set(seen.values()), {2})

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

    def test_public_shape_does_not_vary_with_category(self):
        for n in range(1, 5):
            packet, _ = dev_world(n)
            counts = {law["id"]: 0 for law in packet["laws"]}
            for r in packet["records"]:
                counts[r["law"]] += 1
            self.assertEqual(set(counts.values()), {RECORDS_PER_LAW})
            self.assertEqual([r["id"] for r in packet["records"]], [f"R{i:03d}" for i in range(1, 145)])

    def test_record_position_carries_no_fault_signal(self):
        """Mean position of faults over many worlds should sit near the middle."""
        positions = []
        for n in range(1, 13):
            hidden = dev_world(n)[1]["hidden_records"]
            positions += [int(rid[1:]) / 145 for rid, t in hidden.items() if t["injected"]]
        mean = sum(positions) / len(positions)
        four_sigma = 4 * (1 / 12 / len(positions)) ** 0.5
        self.assertLess(abs(mean - 0.5), four_sigma)


class CommandLine(unittest.TestCase):
    def test_private_world_is_fresh_rebuildable_and_not_printed(self):
        """Uses throwaway worlds in a temporary directory; nothing is kept or scored."""
        with tempfile.TemporaryDirectory() as tmp:
            if any((p / ".git").exists() for p in Path(tmp).resolve().parents):
                self.skipTest("the temporary directory is inside a git worktree, where private worlds are refused")
            hashes = []
            for name in ("a", "b"):
                base = Path(tmp, name)
                done = run_generator("--private", "--public-dir", base / "pub", "--private-dir", base / "priv")
                self.assertEqual(done.returncode, 0, done.stderr)
                truth = loads((base / "priv/truth.json").read_bytes())
                secret = truth["seed"].removeprefix("private:")
                self.assertRegex(secret, r"\A[0-9a-f]{64}\Z")
                self.assertNotIn(secret, done.stdout + done.stderr)
                hashes.append(truth["packet_sha256"])
            self.assertNotEqual(*hashes)
            seed_file = Path(tmp, "seed.txt")
            seed_file.write_text(secret + "\n", "ascii")
            again = Path(tmp, "again")
            done = run_generator("--seed-file", seed_file, "--public-dir", again / "pub", "--private-dir", again / "priv")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual((again / "priv/truth.json").read_bytes(), (base / "priv/truth.json").read_bytes())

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
        "generator": {"argparse", "hashlib", "os", "re", "secrets", "sys", "pathlib", "contract", "oracle", "generator"},
        "evaluator": {"argparse", "platform", "sys", "pathlib", "contract", "oracle", "evaluator"},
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
