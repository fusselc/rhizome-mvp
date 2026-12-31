"""Negative control: Rhizome with its own weights dealt out to the wrong edges.

The edges and the full set of weights are Rhizome's. Only which edge has which weight
changes, by a fixed permutation taken from hashes of the public records.
"""

from ..contract.codec import dumps, sha256
from .graph_core import solve_graph
from .rhizome import typed_weights


def shuffled_weights(edges):
    order = sorted(range(len(edges)), key=lambda i: sha256(b"genesis-shuffle|" + dumps(edges[i])))
    weights = [0] * len(edges)
    for weight, target in zip(typed_weights(edges), order):
        weights[target] = weight
    return weights


def solve(packet):
    return solve_graph(packet, shuffled_weights)
