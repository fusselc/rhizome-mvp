"""Research Group B's candidates. Puts the unmodified Genesis harness on the import path."""

import sys
from pathlib import Path

GENESIS = Path(__file__).resolve().parents[3] / "genesis" / "phase_zero"
if str(GENESIS) not in sys.path:
    sys.path.insert(0, str(GENESIS))
