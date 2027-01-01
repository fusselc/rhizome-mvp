"""Runs the challenger inside the official, unmodified sandbox."""

from . import harness

from genesis.runner.sandbox import run_isolated
from genesis.runner.staging import investigator_files

PARTS = ("__init__.py", "__main__.py", "solver.py", "schedule.py",
         "kernels/__init__.py", "kernels/space.py", "kernels/counts.py")


def files():
    """The public contract plus the challenger. No historical investigator is staged."""
    staged = {path: text for path, text in investigator_files().items() if "/investigators/" not in path}
    for part in PARTS:
        staged[f"challenger/{part}"] = (harness.HERE / part).read_text("utf-8")
    return staged


def run(packet_bytes, arm="adaptive"):
    return run_isolated(packet_bytes, "challenger", [arm], files())
