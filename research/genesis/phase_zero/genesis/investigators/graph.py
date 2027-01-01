"""Ordinary graph baseline: no edge weights, so ids set the order and paths are shortest."""

from .graph_core import solve_graph


def solve(packet):
    return solve_graph(packet)
