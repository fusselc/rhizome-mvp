"""Investigator process: packet bytes on stdin, answer bytes on stdout, nothing else."""

import sys

from genesis.contract.codec import dumps, loads
from genesis.contract.packet import validate_packet

from .solver import solve


def main():
    packet = validate_packet(loads(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(dumps(solve(packet, *sys.argv[1:2])))


if __name__ == "__main__":
    main()
