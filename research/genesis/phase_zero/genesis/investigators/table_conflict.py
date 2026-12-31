"""Conflict-prioritised flat table: the table baseline, searching laws whose rows clash first.

A conventional control for the one signal the graph systems use that the plain table does
not: two rows of the same law at the same inputs whose values cannot both be right. Here
that signal is one self-join and one GROUP BY, with no graph, no edge types and no weights:

    SELECT a.law, COUNT(*) FROM rows a JOIN rows b
      ON a.law = b.law AND a.inputs = b.inputs AND a.id < b.id
     WHERE ABS(a.value - b.value) > a.tolerance + b.tolerance
     GROUP BY a.law ORDER BY COUNT(*) DESC, a.law

The rule search and the tracing are the table's own functions, imported unchanged. The
only differences from table.py:

  * Laws are searched in the order above instead of by id.
  * Each pair of rows the join compares costs one traversal unit, as the published task
    says for every system. Tracing is paid for first, exactly as the table does it, so
    this system never traces less than the table. Pairs the allowance no longer covers
    are not compared and count for nothing.
"""

from collections import Counter

from .common import OutOfWork, Work, assemble, run_laws, trace_queries
from .table import _search, _tracer


def clash_counts(packet, meter):
    """Law -> pairs of its rows at the same inputs that are further apart than noise allows."""
    groups = {}
    for row in sorted(packet["records"], key=lambda r: r["id"]):
        groups.setdefault((row["law"], tuple(row["inputs"])), []).append(row)
    clashes = Counter()
    try:
        for (law_id, _), rows in sorted(groups.items()):
            for i, first in enumerate(rows):
                for second in rows[i + 1 :]:
                    meter.charge()
                    clashes[law_id] += abs(first["value"] - second["value"]) > first["tolerance"] + second["tolerance"]
    except OutOfWork:
        pass
    return clashes


def solve(packet):
    work = Work(packet["limits"])
    chains = trace_queries(packet, _tracer(packet), work.traversal)
    clashes = clash_counts(packet, work.traversal)
    order = sorted((law["id"] for law in packet["laws"]), key=lambda law_id: (-clashes[law_id], law_id))
    return assemble(packet, run_laws(packet, order, _search, work.inference), chains, work)
