"""Rhizome baseline: the graph core driven by the prototype's typed edge tension.

Tension values are EDGE_TENSION_DEFAULTS from backend/app/models.py in hundredths,
copied unchanged and not tuned here. Edge types are inferred from the public packet:
replicates that cannot both be right CONTEST each other, the rest REFINE each other.
"""

from .graph_core import solve_graph

CONTESTS, REFINES = 90, 10


def typed_weights(edges):
    return [
        CONTESTS if abs(a["value"] - b["value"]) > a["tolerance"] + b["tolerance"] else REFINES
        for a, b in edges
    ]


def solve(packet):
    return solve_graph(packet, typed_weights)
