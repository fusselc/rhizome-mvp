"""Makes the official, unmodified Phase Zero harness importable when it is not installed."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PHASE_ZERO = REPO / "research" / "genesis" / "phase_zero"

if str(PHASE_ZERO) not in sys.path:
    sys.path.insert(0, str(PHASE_ZERO))
