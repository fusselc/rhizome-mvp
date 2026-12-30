"""Small worlds whose answers can be checked by hand, plus shared helpers."""

import os
import sys
from functools import lru_cache
from pathlib import Path

from genesis.contract.families import hypothesis_count
from genesis.contract.packet import PACKET_SCHEMA, TASK, validate_packet
from genesis.generator.world import generate

ROOT = Path(__file__).resolve().parent.parent
SYSTEMS = ("table", "symbolic", "graph", "rhizome")


@lru_cache(maxsize=None)
def dev_world(n):
    return generate(f"dev:{n}")


def record(n, law, inputs, value, tolerance=0):
    return {"id": f"R{n:03d}", "law": law, "inputs": list(inputs), "value": value, "tolerance": tolerance}


def claim(n, op, parents, value, mentions=()):
    return {
        "id": f"C{n:03d}",
        "op": op,
        "derived_from": list(parents),
        "mentions": list(mentions),
        "value": value,
    }


def packet(laws, records, claims=(), queries=()):
    """laws: {law id: arity}. The work limit allows a full naive scan."""
    count = {law: sum(r["law"] == law for r in records) for law in laws}
    return validate_packet(
        {
            "schema": PACKET_SCHEMA,
            "task": TASK,
            "limits": {"work_units": sum(count[law] * hypothesis_count(a) for law, a in laws.items())},
            "laws": [{"id": law, "arity": a} for law, a in laws.items()],
            "records": list(records),
            "claims": list(claims),
            "queries": list(queries),
        }
    )


def line_world():
    """y = 2x + 1, read exactly at every x, plus one noisy and one false record.

    By hand: any other line or parabola meets this one at two points at most, so it
    misses at least 8 of the 10 exact records. A modular rule never exceeds 10, so it
    misses x = 5..9. A threshold rule takes two values and so matches at most two.
    Only a=2, b=1 survives, written as a line or as a parabola with a=0.
    """
    rows = [record(x + 1, "L01", [x], 2 * x + 1) for x in range(10)]
    rows.append(record(11, "L01", [4], 10, tolerance=1))  # true value 9: noise
    rows.append(record(12, "L01", [3], 20))  # true value 7: contradiction
    claims = [
        claim(1, "reading", ["R001"], 1),
        claim(2, "reading", ["R011"], 10),
        claim(3, "reading", ["R012"], 20),
        claim(4, "sum", ["C001", "C002"], 11, mentions=["C003"]),
        claim(5, "max", ["C004", "C003"], 20),
    ]
    return packet({"L01": 1}, rows, claims, ["C004", "C005"])


def split_world():
    """Two records say f(0) = 5, two say f(0) = 9, and nothing else is known.

    By hand: a rule with f(0)=5 misses two records, as does one with f(0)=9; any other
    value misses four. So both groups stay possible, every record is undetermined, but
    a claim resting on one record from each side is certain to contain a false one.
    """
    rows = [record(i + 1, "L01", [0], v) for i, v in enumerate((5, 5, 9, 9))]
    claims = [claim(i, "reading", [f"R{i:03d}"], v) for i, v in ((1, 5), (2, 5), (3, 9))]
    claims += [claim(4, "sum", ["C001", "C002"], 10), claim(5, "sum", ["C001", "C003"], 14)]
    return packet({"L01": 1}, rows, claims, ["C004", "C005"])


def silent_world():
    """Three exact records, all f(0) = 5. The rule must have f(0) = 5 and is otherwise open."""
    return packet({"L01": 1}, [record(i, "L01", [0], 5) for i in (1, 2, 3)])


def child_env(**extra):
    keep = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME")}
    return {**keep, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1", **extra}


def isolation_expected():
    """Linux machines run the sandbox tests; CI sets the flag so they can never be skipped."""
    return sys.platform == "linux" or os.environ.get("GENESIS_REQUIRE_ISOLATION") == "1"
