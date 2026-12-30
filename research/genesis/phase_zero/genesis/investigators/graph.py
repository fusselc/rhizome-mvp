"""Ordinary graph baseline: the same nodes and links as Rhizome, every edge equal."""

from .graph_core import solve_graph


def solve(packet):
    return solve_graph(packet, {r["id"]: 0 for r in packet["records"]}, lambda node: 1)
