"""Runs the completed historical studies from their own commits, unmodified.

Nothing is copied into this directory. The files are extracted from the pinned commits into
a temporary directory when they are needed.
"""

import importlib
import os
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from . import harness

ASTRA = "c72f98a7b88eac50b9adf0c7bde9f282b73b36c9"
GROUP_B = "680bedd22a393155c627179966e3e99e5a5e454b"
PATHS = {ASTRA: "research/astra", GROUP_B: "research/architecture/group_b"}


def _git(*args):
    return subprocess.run(["git", "-C", str(harness.REPO), *args], check=True, capture_output=True).stdout


def available():
    try:
        for commit in PATHS:
            _git("cat-file", "-e", f"{commit}^{{commit}}")
    except (OSError, subprocess.CalledProcessError):
        return False
    return True


def show(commit, path):
    return _git("show", f"{commit}:{path}")


@lru_cache(maxsize=None)
def root(commit):
    """A directory holding the study's files as they are in the commit."""
    final = Path(tempfile.gettempdir()) / f"challenger-history-{os.getuid()}-{commit}"
    if not final.exists():
        fresh = Path(tempfile.mkdtemp(prefix="challenger-history-"))
        subprocess.run(["tar", "-x", "-C", str(fresh)], input=_git("archive", commit, PATHS[commit]), check=True)
        try:
            fresh.rename(final)
        except OSError:  # another process got there first
            if not final.exists():
                raise
    for name in _git("ls-tree", "-r", "--name-only", commit, PATHS[commit]).decode().split():
        if name.endswith(".py") and (final / name).read_bytes() != show(commit, name):
            raise RuntimeError(f"{final / name} differs from {commit}")
    return final


def _module(commit, folder, name):
    path = str(root(commit) / folder)
    if path not in sys.path:
        sys.path.append(path)
    return importlib.import_module(name)


def astra():
    return _module(ASTRA, "research", "astra.solver")


def group_b(name):
    return _module(GROUP_B, PATHS[GROUP_B], f"lab.{name}")


def run_astra(packet_bytes, policy):
    """As Group A ran it: its solver and the public contract alone in the official sandbox."""
    from genesis.runner.sandbox import run_isolated
    from genesis.runner.staging import investigator_files

    files = {path: text for path, text in investigator_files().items() if "/investigators/" not in path}
    files["solver.py"] = show(ASTRA, "research/astra/solver.py").decode()
    return run_isolated(packet_bytes, "solver", [policy], files)
