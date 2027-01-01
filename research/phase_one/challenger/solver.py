"""The challenger: answers a Genesis packet with a counting view and a shared reachability join.

Full allowance: read every record once, then answer every question from the counts.
Short record allowance: read the records a schedule picks, then answer whatever is already
certain. With `possible` the rules that miss at most k of the records read so far, and
`certain` the rules that stay within k even if every unread record goes against them, the
admissible rules lie between the two. An answer is given only when it follows from that.
"""

from genesis.contract.answer import ANSWER_SCHEMA
from genesis.contract.packet import MAX_FAULTS

from .kernels.counts import Counts

ARMS = ("adaptive", "adaptive_clash", "static", "static_skip")


class Evidence:
    """What has been read about one law, and what follows from it."""

    def __init__(self, law, families, k=MAX_FAULTS):
        self.id, self.k = law["id"], k
        self.view = Counts(law["arity"], families)
        self.records = {}
        self.unread = {}
        self.clash = None  # optional: remaining unread ids -> faults they must contain
        self._bounds = None

    def expect(self, record):
        self.records[record["id"]] = self.unread[record["id"]] = record

    def read(self, rid):
        self.view.add(self.unread.pop(rid))
        self._bounds = None

    @property
    def bounds(self):
        """(possible, certain, spent). spent: the unread records must all agree."""
        if self._bounds is None:
            left = len(self.unread)
            unavoidable = self.clash(self.unread) if self.clash and left else 0
            possible = self.view.within(self.k - unavoidable)
            certain = self.view.within(self.k - left) if left else possible
            self._bounds = possible, certain, bool(left) and not self.view.within(self.k - 1)
        return self._bounds

    def label(self, rid):
        possible, certain, spent = self.bounds
        if not possible:
            return "unresolved"  # the published fault bound is broken
        if rid in self.unread:
            return "consistent" if spent else "unresolved"
        missed = self.view.missed[rid]
        hit = possible & missed
        if not hit:
            return "consistent"
        if hit == possible:
            return "contradictory"
        return "undetermined" if certain & missed and certain & ~missed else "unresolved"

    def law(self):
        possible, certain, _ = self.bounds
        if possible:
            # Same function as an admissible rule means the same misses, so one class among
            # the possible rules is one class among the admissible ones.
            rules = self.view.witnesses(possible)
            if len(rules) == 1:
                return {"status": "determined", "rule": _rule(rules[0])}
            if certain:
                rules = self.view.witnesses(certain)
                if len(rules) == 2:
                    return {"status": "underdetermined", "witnesses": [_rule(r) for r in rules]}
        return {"status": "unresolved"}

    def touch(self, roots):
        """What is certain about the admissible rules and this set of this law's records.

        "all": every rule misses one of them. "none": no rule does. "some": neither.
        "not all" and "a hit" are halves of "some". None: nothing is certain yet.
        """
        possible, certain, spent = self.bounds
        if not possible:
            return None
        clean, whole = possible, True
        for rid in roots:
            if rid in self.unread:
                whole = whole and spent
            else:
                clean &= ~self.view.missed[rid]
        if not clean:
            return "all"
        if clean == possible:
            return "none" if whole else None
        hit = certain & ~clean
        kept = whole and certain & clean
        return "some" if hit and kept else "a hit" if hit else "not all" if kept else None


def _rule(rule):
    return {"family": rule[0], "params": list(rule[1])}


def joint(touches):
    """Claim status from one touch per law. Laws vary independently."""
    if "all" in touches:
        return "tainted"
    if all(t == "none" for t in touches):
        return "sound"
    if all(t in ("none", "some", "not all") for t in touches) and "some" in touches:
        return "indeterminate"
    return "unresolved"


class Case:
    """A packet, its evidence, and the traced sources of its queries."""

    def __init__(self, packet, k=MAX_FAULTS):
        self.packet = packet
        families = packet["task"]["families"]
        self.laws = {law["id"]: Evidence(law, families, k) for law in packet["laws"]}
        self.law_of = {}
        for r in sorted(packet["records"], key=lambda r: r["id"]):
            self.laws[r["law"]].expect(r)
            self.law_of[r["id"]] = r["law"]
        self.reads = self.traversal = 0
        self.hops = self._trace(packet["limits"]["traversal"])
        self.roots = {}  # traced query -> {law id: its source records in that law}
        for cid in sorted(packet["queries"]):
            if cid in self.hops:
                per_law = {}
                for rid in self.hops[cid]:
                    per_law.setdefault(self.law_of[rid], []).append(rid)
                self.roots[cid] = {law: frozenset(ids) for law, ids in per_law.items()}

    def _trace(self, allowance):
        """claim -> {source record: the parent that leads to it}, shared by all queries.

        One unit per link followed and one per source carried across it. A claim is
        expanded once however many queries rest on it.
        """
        links = {c["id"]: c["derived_from"] for c in self.packet["claims"]}
        hops = {}
        for query in sorted(self.packet["queries"]):
            stack = [query]
            while stack:
                claim = stack[-1]
                if claim in hops:
                    stack.pop()
                    continue
                missing = [p for p in links[claim] if p in links and p not in hops]
                if missing:
                    stack += missing
                    continue
                cost = sum(1 + len(hops[p]) if p in links else 1 for p in links[claim])
                if self.traversal + cost > allowance:
                    break
                self.traversal += cost
                through = {}
                for parent in reversed(links[claim]):
                    through.update(dict.fromkeys(hops[parent], parent) if parent in links else {parent: parent})
                hops[claim] = through
                stack.pop()
        return hops

    def chain(self, claim, record):
        path = [claim]
        while claim != record:
            claim = self.hops[claim][record]
            path.append(claim)
        return path

    def read(self, rid):
        self.laws[self.law_of[rid]].read(rid)
        self.reads += 1

    def status(self, cid):
        return joint([self.laws[law].touch(ids) for law, ids in self.roots[cid].items()])

    def answer(self):
        claims = {cid: {"status": "unresolved", "sources": {}} for cid in self.packet["queries"]}
        for cid in self.roots:
            claims[cid] = {"status": self.status(cid),
                           "sources": {rid: self.chain(cid, rid) for rid in self.hops[cid]}}
        return {
            "schema": ANSWER_SCHEMA,
            "laws": {lid: law.law() for lid, law in self.laws.items()},
            "records": {rid: self.laws[lid].label(rid) for rid, lid in self.law_of.items()},
            "claims": claims,
            "work": {"inference": self.reads, "traversal": self.traversal},
        }


def solve(packet, arm="adaptive", settle=False):
    """settle: stop as soon as every traced query is settled, whatever is left to spend."""
    case = Case(packet)
    budget = packet["limits"]["inference"]
    short = settle or budget < len(packet["records"])
    if short or arm == "adaptive_clash":
        from . import schedule  # loaded only when something has to be chosen
    if arm == "adaptive_clash":
        for law in case.laws.values():
            law.clash = schedule.clash_bound(case, law)
    if short:
        schedule.run(case, arm, budget, settle)
    else:
        for rid in case.law_of:
            case.read(rid)
    return case.answer()
