"""Evaluation seeds come from the commit that froze the code, so nobody could choose them.

    python3 -m challenger.seeds COMMIT results/seeds.json
"""

import json
import sys
from hashlib import sha256


def evaluation_seeds(commit, count=30):
    return [int(sha256(f"challenger|{commit}|{i}".encode()).hexdigest()[:12], 16) for i in range(count)]


if __name__ == "__main__":
    with open(sys.argv[2], "w", encoding="utf-8") as out:
        json.dump({"commit": sys.argv[1], "seeds": evaluation_seeds(sys.argv[1])}, out, indent=1)
        out.write("\n")
