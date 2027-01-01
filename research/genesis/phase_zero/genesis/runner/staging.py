"""What a run is made of: the files investigators get, their limits, and the run manifest.

The runner writes the manifest from this module and the evaluator checks it against the
same module, so a run made with other code or other limits is refused. The manifest is
the runner's own statement. Someone who controls the runner's machine could forge one.
"""

from pathlib import Path

from ..contract.codec import dumps, sha256

PACKAGE = Path(__file__).resolve().parent.parent
RUN_SCHEMA = "genesis.run/2"

# One budget for all systems, enforced from outside. The work allowances in the packet are
# a second budget, which each system keeps for itself.
LIMITS = {
    "cpu_seconds": 60,
    "wall_seconds": 120,
    "memory_bytes": 512 * 1024 * 1024,
    "stdout_bytes": 4 * 1024 * 1024,
    "stderr_bytes": 64 * 1024,
}


def investigator_files():
    """The only project files an investigator can see: public contract and the systems."""
    files = {"genesis/__init__.py": ""}
    for part in ("contract", "investigators"):
        for path in sorted((PACKAGE / part).glob("*.py")):
            files[f"genesis/{part}/{path.name}"] = path.read_text("utf-8")
    return files


def manifest_header(packet_bytes):
    return {
        "schema": RUN_SCHEMA,
        "packet_sha256": sha256(packet_bytes),
        "staged_code_sha256": sha256(dumps(investigator_files())),
        "limits": LIMITS,
    }
