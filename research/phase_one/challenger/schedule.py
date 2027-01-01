"""Which records to read when not all of them can be.

Planning is optimistic. For each law we assume the rule that currently misses the fewest
records is true and that every unread record will agree with it. Under that assumption,
settling a question is a covering problem: every rule that could still change the answer
must be missed k + 1 times, so a greedy set multicover gives the records to read. A query
needs the union over its laws. We go for the query whose needs settle the most queries per
record, read one record, and replan a law only when a value was not the one assumed.

The static order uses the inputs, the claims and the size of the budget, never a value. It
opens with the set of whole laws that fits the budget and completes the most queries.
"""

from collections import Counter

from genesis.contract.families import predict

from .kernels.counts import at_most, carry

EXHAUSTIVE = 12  # up to this many laws, every set of laws is tried

class Planner:
    def __init__(self, case):
        self.case = case
        self.index = {rid: 1 << i for i, rid in enumerate(case.law_of)}
        self.names = list(case.law_of)
        self.open = {cid: dict(laws) for cid, laws in case.roots.items()}
        self.plans = {}  # (law, roots) -> (bitmap of records to read, one law is enough)
        self.beliefs = {}  # law -> {unread record: miss bitmap if it agrees with the favourite}
        self.order = {}  # (law, roots) -> records to read, in planned order

    def belief(self, lid):
        if lid not in self.beliefs:
            law = self.case.laws[lid]
            view, favourites = law.view, 0
            for k in range(law.k + 1):
                favourites = view.within(k)
                if favourites:
                    break
            rule = favourite(view.space, favourites or view.space.valid)
            self.beliefs[lid] = rule, {
                rid: view.space.missed({**r, "value": predict(*rule, r["inputs"])})
                for rid, r in law.unread.items()
            }
        return self.beliefs[lid]

    def plan(self, lid, roots):
        """Records that would settle these roots of this law if the favourite were right."""
        key = lid, roots
        if key in self.plans:
            return self.plans[key]
        law = self.case.laws[lid]
        possible, _, spent = law.bounds
        rule, assumed = self.belief(lid)
        missed = law.view.missed
        read = [rid for rid in roots if rid in missed]
        doubted = [rid for rid in read if disagrees(rule, law.records[rid])]
        planes, todo, chosen = list(law.view.planes), dict(assumed), []
        if doubted:  # aim to show that no rule satisfies all the roots
            blocking = possible
            for rid in read:
                blocking &= ~missed[rid]
        else:  # aim to show that every rule satisfies every root
            blocking = 0
            for rid in read:
                blocking |= missed[rid]
            for rid in sorted(roots - missed.keys()):
                chosen.append(rid)
                bitmap = todo.pop(rid)
                carry(planes, bitmap)
                blocking |= bitmap
            blocking = at_most(planes, law.k, blocking & possible)
            if spent:
                chosen = []
        while blocking and todo:
            best, gain = None, 0
            for rid, bitmap in todo.items():
                kills = (blocking & bitmap).bit_count()
                if kills > gain:
                    best, gain = rid, kills
            if best is None:  # no record separates what is left: only a full read settles it
                chosen += todo
                break
            chosen.append(best)
            carry(planes, todo.pop(best))
            blocking = at_most(planes, law.k, blocking)
        bits = 0
        for rid in chosen:
            bits |= self.index[rid]
        self.order[key] = chosen
        self.plans[key] = bits, bool(doubted)
        return self.plans[key]

    def needs(self, cid):
        """Bitmap of the records this query still needs, under the favourites."""
        union, alone = 0, None
        for lid, roots in self.open[cid].items():
            bits, enough = self.plan(lid, roots)
            if enough and (alone is None or bits.bit_count() < alone.bit_count()):
                alone = bits
            union |= bits
        return union if alone is None else alone

    def next(self, budget):
        """The record to read next, or None when no open query can be settled."""
        needs = {cid: self.needs(cid) for cid in self.open}
        needs = {cid: bits for cid, bits in needs.items() if 0 < bits.bit_count() <= budget}
        if not needs:
            return None
        sizes = {}
        for bits in needs.values():
            sizes[bits] = sizes.get(bits, 0) + 1
        best = max(sizes, key=lambda bits: (
            sum(n for other, n in sizes.items() if not other & ~bits) / bits.bit_count(),
            -bits.bit_count(), -bits))
        votes = {}
        for bits, n in sizes.items():
            shared = bits & best
            while shared:
                low = shared & -shared
                votes[low] = votes.get(low, 0) + n
                shared ^= low
        pick = max(votes, key=lambda low: (votes[low], -low))
        return self.names[pick.bit_length() - 1]

    def read(self, rid):
        case, lid = self.case, self.case.law_of[rid]
        law = case.laws[lid]
        _, assumed = self.belief(lid)
        expected = assumed.pop(rid)
        case.read(rid)
        if law.view.missed[rid] != expected:
            del self.beliefs[lid]
        # Even an expected value moves the counts, so plans for this law are remade; the
        # favourite and its predictions, which are the expensive part, are kept.
        for key in [key for key in self.plans if key[0] == lid]:
            del self.plans[key]
        for cid in [cid for cid, laws in self.open.items() if lid in laws]:
            if case.status(cid) != "unresolved":
                del self.open[cid]


def favourite(space, among):
    """A rule to assume true: the median one, or one near the middle when there are many."""
    if among.bit_count() <= 64:
        rules = list(space.members(among))
        return rules[len(rules) // 2]
    middle = space.valid.bit_length() // 2
    return next(space.members(among >> middle << middle or among))


def disagrees(rule, record):
    return abs(predict(*rule, record["inputs"]) - record["value"]) > record["tolerance"]


def leftovers(case):
    """Unread records, smallest remaining law first, for knowledge nobody asked about."""
    laws = sorted(case.laws.values(), key=lambda law: (len(law.unread), law.id))
    return [rid for law in laws for rid in law.unread]


def static_order(case, budget):
    """Every record, in an order that no value has influenced."""
    laws = list(case.laws.values())
    bit = {law.id: 1 << i for i, law in enumerate(laws)}
    needs = Counter(sum(bit[lid] for lid in roots) for roots in case.roots.values())
    uses = Counter(rid for roots in case.roots.values() for ids in roots.values() for rid in ids)

    def worth(chosen):
        size = sum(len(law.records) for law in laws if chosen & bit[law.id])
        done = sum(n for need, n in needs.items() if not need & ~chosen)
        return (done, -size, -chosen) if size <= budget else (-1, -size, -chosen)

    chosen = 0
    if len(laws) <= EXHAUSTIVE:
        chosen = max(range(1 << len(laws)), key=worth)
    order = [law for law in laws if chosen & bit[law.id]]
    rest = [law for law in laws if not chosen & bit[law.id]]
    while rest:  # then whatever completes the most queries per record
        def rate(law):
            done = sum(n for need, n in needs.items() if need & ~chosen and not need & ~(chosen | bit[law.id]))
            return done / len(law.records), sum(uses[rid] for rid in law.records), law.id

        law = max(rest, key=rate)
        rest.remove(law)
        order.append(law)
        chosen |= bit[law.id]
    return [rid for law in order for rid in sorted(law.records, key=lambda rid: (-uses[rid], rid))]


def clash_bound(case, law):
    """Group records by input. Returns unread ids -> faults that must be among them.

    Readings of one input that share no common value cannot all be right. One traversal unit
    per pair compared. Without the allowance for a law, no bound is used for it.
    """
    groups = {}
    for r in law.records.values():
        groups.setdefault(tuple(r["inputs"]), []).append(r)
    groups = [g for g in groups.values() if len(g) > 1]
    pairs = sum(len(g) * (len(g) - 1) // 2 for g in groups)
    if not groups or case.traversal + pairs > case.packet["limits"]["traversal"]:
        return None
    case.traversal += pairs

    def bound(unread):
        total = 0
        for group in groups:
            spans = [(r["value"] - r["tolerance"], r["value"] + r["tolerance"])
                     for r in group if r["id"] in unread]
            if len(spans) > 1:
                total += len(spans) - max(sum(lo <= at <= hi for lo, hi in spans) for at, _ in spans)
        return total

    return bound


def run(case, arm, budget, settle=False):
    if arm.startswith("static"):
        for rid in static_order(case, budget):
            if case.reads == budget:
                return
            if arm == "static_skip" and _idle(case, case.law_of[rid]):
                continue
            case.read(rid)
        if arm == "static_skip" and not settle:
            for rid in leftovers(case)[: budget - case.reads]:
                case.read(rid)
        return
    if arm == "adaptive_clash":
        for law in case.laws.values():
            law.clash = clash_bound(case, law)
    planner = Planner(case)
    while case.reads < budget and (rid := planner.next(budget - case.reads)) is not None:
        planner.read(rid)
    if not settle:
        for rid in leftovers(case)[: budget - case.reads]:
            case.read(rid)


def _idle(case, lid):
    """No unsettled query rests on this law."""
    return all(lid not in laws or case.status(cid) != "unresolved" for cid, laws in case.roots.items())
