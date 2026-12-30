"""Rhizome baseline: the graph core driven by the prototype's typed edge tension.

Tension values are EDGE_TENSION_DEFAULTS from backend/app/models.py in hundredths,
copied unchanged and not tuned here. Edge types are inferred from the public packet:
replicates that cannot both be right CONTEST each other, the rest REFINE each other.
"""

from .graph_core import replicate_neighbours, solve_graph

CONTESTS, REFINES, EXTENDS = 90, 10, 20


def edge_tension(r, other):
    apart = abs(r["value"] - other["value"]) > r["tolerance"] + other["tolerance"]
    return CONTESTS if apart else REFINES


def solve(packet):
    neighbours = replicate_neighbours(packet["records"])
    tension = {
        r["id"]: sum(edge_tension(r, o) for o in neighbours[r["id"]]) for r in packet["records"]
    }
    return solve_graph(packet, tension, lambda node: EXTENDS + tension.get(node, 0))
