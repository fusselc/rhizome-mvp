"""The counting view as a drop-in for Group B's stream systems.

The interface is theirs: apply, report and audit, with the same outputs. Nothing is stored
beyond the counts and the live records' bitmaps, and in particular no reasons.
"""

from genesis.contract.packet import MAX_FAULTS

from .kernels.counts import Counts
from .kernels.space import positions


class CountsStream:
    def __init__(self, arity):
        self.view = Counts(arity)
        self.units = 0  # one per record checked against the whole rule set

    def apply(self, kind, r):
        if kind == "add":
            self.view.add(r)
            self.units += 1
        else:
            self.view.retract(r)  # the bitmap is at hand, so nothing is checked again

    def report(self):
        """The law's status, every admissible rule with its misses, and each record's label."""
        view = self.view
        admissible = view.within(MAX_FAULTS)
        misses, labels = {i: [] for i in positions(admissible)}, {}
        for rid, missed in view.missed.items():
            hit = admissible & missed
            labels[rid] = "consistent" if not hit else "contradictory" if hit == admissible else "undetermined"
            for i in positions(hit):
                misses[i].append(rid)
        rules = dict(zip(view.space.members(admissible), map(frozenset, misses.values())))
        return {"status": "determined" if self._single(admissible) else "underdetermined",
                "rules": rules, "labels": labels}

    def _single(self, admissible):
        return bool(admissible) and not admissible & ~self._same(admissible)

    def _same(self, admissible):
        return self.view.space.equal_to(next(self.view.space.members(admissible)))

    def audit(self):
        """record id -> would the conclusion change if that record were withdrawn?

        Withdrawing r lets in exactly the rules with one miss too many that miss r.
        """
        view = self.view
        admissible = view.within(MAX_FAULTS)
        if not self._single(admissible):  # more rules cannot make them agree
            return dict.fromkeys(view.missed, False)
        waiting = view.within(MAX_FAULTS + 1) & ~admissible & ~self._same(admissible)
        return {rid: bool(waiting & missed) for rid, missed in view.missed.items()}
