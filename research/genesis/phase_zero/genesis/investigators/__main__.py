"""Investigator process: packet bytes on stdin, answer bytes on stdout, nothing else."""

import sys

from ..contract.codec import dumps, loads
from ..contract.packet import validate_packet
from . import graph, graph_degree, rhizome, rhizome_shuffled, symbolic, table, table_conflict

SYSTEMS = {
    "table": table.solve,
    "table_conflict": table_conflict.solve,
    "symbolic": symbolic.solve,
    "graph": graph.solve,
    "graph_degree": graph_degree.solve,
    "rhizome": rhizome.solve,
    "rhizome_shuffled": rhizome_shuffled.solve,
}


def main():
    packet = validate_packet(loads(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(dumps(SYSTEMS[sys.argv[1]](packet)))


if __name__ == "__main__":
    main()
