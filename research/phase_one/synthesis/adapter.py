"""One public packet in, one strict answer out. Nothing is registered in Genesis."""

import sys

from genesis.contract.answer import validate_answer
from genesis.contract.codec import dumps, loads

from .engine import CELLS, Session


def solve(packet, policy="111"):
    if policy not in CELLS:
        raise ValueError("expected ABC bits")
    session = Session(packet, policy, public=True)
    return validate_answer(packet, session.run().answer)


if __name__ == "__main__":
    policy = sys.argv[1] if len(sys.argv) == 2 else "111"
    sys.stdout.buffer.write(dumps(solve(loads(sys.stdin.buffer.read()), policy)))
