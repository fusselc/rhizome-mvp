"""Degree-aware graph: Rhizome's edges, all given one weight, so only their number counts.

The weight is Rhizome's REFINES value. The one difference from Rhizome is that an edge
between conflicting records is not treated specially.
"""

from .graph_core import solve_graph
from .rhizome import REFINES


def solve(packet):
    return solve_graph(packet, lambda edges: [REFINES] * len(edges))
