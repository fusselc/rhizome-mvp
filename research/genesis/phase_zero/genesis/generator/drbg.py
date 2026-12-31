"""Deterministic random stream: SHA-256 in counter mode.

Used instead of `random` for two reasons: the output cannot change between Python
versions, and public values reveal nothing about the seed or the rest of the stream.
"""

import hashlib


class DRBG:
    def __init__(self, seed):
        self._key = hashlib.sha256(b"genesis-phase-zero/1|" + seed.encode("utf-8")).digest()
        self._counter = 0

    def fork(self, name):
        """Independent stream, so drawing more from one part cannot shift another."""
        return DRBG(self._key.hex() + "|" + name)

    def bits64(self):
        block = hashlib.sha256(self._key + self._counter.to_bytes(8, "big")).digest()
        self._counter += 1
        return int.from_bytes(block[:8], "big")

    def below(self, n):
        limit = (1 << 64) - (1 << 64) % n
        while True:
            value = self.bits64()
            if value < limit:
                return value % n

    def between(self, lo, hi):
        return lo + self.below(hi - lo + 1)

    def choice(self, items):
        return items[self.below(len(items))]

    def shuffled(self, items):
        out = list(items)
        for i in range(len(out) - 1, 0, -1):
            j = self.below(i + 1)
            out[i], out[j] = out[j], out[i]
        return out

    def sample(self, items, k):
        return self.shuffled(items)[:k]
