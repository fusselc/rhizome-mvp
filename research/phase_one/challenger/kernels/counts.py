"""Kernel A: a counting view over the hypothesis space, held as bit slices.

The state is how many records each rule misses, one bit plane per binary digit, plus the
bitmap of each live record. Adding a record is a ripple-carry addition and withdrawing it
is the same circuit with borrows, so no history of reasons is kept or needed.
"""

from genesis.contract.families import domain_points, predict

from .space import space_for


def carry(planes, bitmap):
    """Add one to the count of every rule in bitmap."""
    for i, plane in enumerate(planes):
        if not bitmap:
            return
        planes[i] = plane ^ bitmap
        bitmap &= plane
    if bitmap:
        planes.append(bitmap)


def borrow(planes, bitmap):
    """Subtract one from the count of every rule in bitmap. Undoes carry exactly."""
    for i, plane in enumerate(planes):
        if not bitmap:
            break
        planes[i] = plane = plane ^ bitmap
        bitmap &= plane
    while planes and not planes[-1]:
        planes.pop()


def at_most(planes, k, among):
    """The rules in among whose count is at most k."""
    if k < 0:
        return 0
    if k >> len(planes):
        return among
    below, equal = 0, among
    for i in range(len(planes) - 1, -1, -1):
        ones = equal & planes[i]
        if k >> i & 1:
            below |= equal ^ ones
            equal = ones
        else:
            equal ^= ones
    return below | equal


class Counts:
    def __init__(self, arity, families=None):
        self.space = space_for(arity, families)
        self.planes = []  # planes[i] holds binary digit i of every rule's miss count
        self.missed = {}  # live record id -> bitmap of the rules that miss it
        self.readings = {}  # (input, value, tolerance) -> [that bitmap, live records sharing it]

    def add(self, record):
        if record["id"] in self.missed:
            raise ValueError(f"{record['id']} is already live")
        key = (*record["inputs"], record["value"], record["tolerance"])
        reading = self.readings.get(key)
        if reading is None:
            reading = self.readings[key] = [self.space.missed(record), 0]
        reading[1] += 1
        self.missed[record["id"]] = reading[0]
        carry(self.planes, reading[0])

    def retract(self, record):
        borrow(self.planes, self.missed.pop(record["id"]))
        key = (*record["inputs"], record["value"], record["tolerance"])
        self.readings[key][1] -= 1
        if not self.readings[key][1]:
            del self.readings[key]

    def within(self, k):
        """Bitmap of the rules that miss at most k live records."""
        return at_most(self.planes, k, self.space.valid)

    def report(self, k):
        admissible = self.within(k)
        if not admissible:
            return "empty", [], {}
        labels = {}
        for rid, missed in self.missed.items():
            hit = admissible & missed
            labels[rid] = "consistent" if not hit else "contradictory" if hit == admissible else "undetermined"
        rules = self.witnesses(admissible)
        return ("underdetermined" if len(rules) == 2 else "determined"), rules, labels

    def witnesses(self, admissible):
        """One rule when all admissible rules are the same function, else two that differ."""
        rules = self.space.members(admissible)
        first = next(rules)
        points = domain_points(self.space.arity)
        values = [predict(*first, point) for point in points]
        for rule in rules:
            if any(predict(*rule, point) != value for point, value in zip(points, values)):
                return [first, rule]
        return [first]

    def touch(self, record_ids, k):
        admissible = clean = self.within(k)
        for rid in record_ids:
            clean &= ~self.missed[rid]
        return "all" if not clean else "none" if clean == admissible else "some"
