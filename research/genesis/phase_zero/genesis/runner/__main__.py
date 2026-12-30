"""Runner process: gives every system the same packet bytes. It is never told where truth is."""

import argparse
import sys
from pathlib import Path

from ..contract.codec import dumps, loads, sha256
from ..contract.packet import validate_packet
from .sandbox import LIMITS, IsolationError, investigator_files, run_isolated

SYSTEMS = ("table", "symbolic", "graph", "rhizome")


def run_all(packet_bytes, out_dir):
    """Run the four systems one after another; write raw answers and a run manifest."""
    validate_packet(loads(packet_bytes))
    files = investigator_files()
    out_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema": "genesis.run/1",
        "packet_sha256": sha256(packet_bytes),
        "staged_code_sha256": sha256(dumps(files)),
        "limits": LIMITS,
        "systems": {},
    }
    for name in SYSTEMS:
        result = run_isolated(packet_bytes, "genesis.investigators", [name], files)
        (out_dir / f"{name}.json").write_bytes(result["stdout"])
        (out_dir / f"{name}.stderr").write_bytes(result["stderr"])
        manifest["systems"][name] = {
            "outcome": result["outcome"],
            "exit": result["exit"],
            "answer_sha256": sha256(result["stdout"]),
            "stdin_sha256": sha256(packet_bytes),
            "wall_ms": result["wall_ms"],
            "cpu_ms": result["cpu_ms"],
            "max_rss_kib": result["max_rss_kib"],
        }
    (out_dir / "run.json").write_bytes(dumps(manifest))
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.runner")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--answers-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest = run_all(args.packet.read_bytes(), args.answers_dir)
    except IsolationError as exc:
        print(f"refusing to run: {exc}", file=sys.stderr)
        return 3
    for name, entry in manifest["systems"].items():
        print(f"{name:9} {entry['outcome']}  cpu {entry['cpu_ms']} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
