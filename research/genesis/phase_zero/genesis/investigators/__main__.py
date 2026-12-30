"""Investigator process: packet bytes on stdin, answer bytes on stdout, nothing else."""

import sys

from ..contract.codec import dumps, loads
from ..contract.packet import validate_packet
from . import graph, rhizome, symbolic, table

SYSTEMS = {"table": table.solve, "symbolic": symbolic.solve, "graph": graph.solve, "rhizome": rhizome.solve}


def main():
    packet = validate_packet(loads(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(dumps(SYSTEMS[sys.argv[1]](packet)))


if __name__ == "__main__":
    main()
