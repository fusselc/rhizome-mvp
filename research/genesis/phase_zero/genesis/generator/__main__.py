"""Generator process: python -m genesis.generator --help"""

import argparse
import os
import re
import secrets
import sys
from pathlib import Path

from ..contract.codec import dumps, sha256
from .world import generate


def _inside_git_worktree(path):
    return any((parent / ".git").exists() for parent in [path, *path.parents])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.generator")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dev-seed", type=int, help="public development seed")
    source.add_argument("--private", action="store_true", help="draw a fresh 256-bit seed from the OS")
    source.add_argument("--seed-file", type=Path, help="rebuild a private world from a saved 64-hex seed")
    parser.add_argument("--public-dir", type=Path, required=True)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--work-percent", type=int, default=100, help="work allowance, 100 = exhaustive scan")
    args = parser.parse_args(argv)

    public_dir, private_dir = args.public_dir.resolve(), args.private_dir.resolve()
    if public_dir == private_dir or public_dir in private_dir.parents or private_dir in public_dir.parents:
        parser.error("public and private directories must not contain each other")
    if not 0 <= args.work_percent <= 1000:
        parser.error("--work-percent must be between 0 and 1000")
    if args.dev_seed is not None:
        seed = f"dev:{args.dev_seed}"
    else:
        if _inside_git_worktree(private_dir):
            parser.error("a private world must be written outside any git worktree")
        value = secrets.token_hex(32) if args.private else args.seed_file.read_text("ascii").strip()
        if not re.fullmatch(r"[0-9a-f]{64}", value):
            parser.error("the seed file must hold exactly 64 lowercase hex digits")
        seed = f"private:{value}"

    packet_path, truth_path = public_dir / "packet.json", private_dir / "truth.json"
    if packet_path.exists() or truth_path.exists():
        parser.error("refusing to overwrite an existing world")
    packet, truth = generate(seed, args.work_percent)
    packet_bytes, truth_bytes = dumps(packet), dumps(truth)
    public_dir.mkdir(parents=True, exist_ok=True)
    private_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    packet_path.write_bytes(packet_bytes)
    fd = os.open(truth_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(truth_bytes)
    # The truth hash is a safe commitment for private worlds: it covers the 256-bit seed.
    print(f"packet {sha256(packet_bytes)}")
    print(f"truth  {sha256(truth_bytes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
