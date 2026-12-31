"""Fast status check for candidate laws, used only while searching for one.

Each set of rules is one big integer with a bit per rule, so a record is checked against
every rule at once. The oracle does the same job by plain enumeration and has the final
word: generation stops if the two ever disagree.
"""

from functools import lru_cache

from ..contract.families import domain_points, enumerate_family, families_for, predict, signature


class RuleSpace:
    def __init__(self, arity, allowed):
        rules = [(f, p) for f in families_for(arity, allowed) for p in enumerate_family(f)]
        self.everything = (1 << len(rules)) - 1
        self.points = domain_points(arity)
        self.agreeing = {point: {} for point in self.points}  # point -> value -> rules
        same = {}
        for i, (family, params) in enumerate(rules):
            for point in self.points:
                at = self.agreeing[point]
                value = predict(family, params, point)
                at[value] = at.get(value, 0) | 1 << i
            key = signature(family, params)
            same[key] = same.get(key, 0) | 1 << i
        self.equivalent = {}  # lowest rule of a class -> the whole class
        for members in same.values():
            self.equivalent[members & -members] = members

    def is_determined(self, rows):
        """rows: (point, value, tolerance). True if all admissible rules are equivalent."""
        one = two = three = 0  # rules with at least that many misses; three is MAX_FAULTS + 1
        for point, value, tolerance in rows:
            at = self.agreeing[point]
            fits = 0
            for v in range(value - tolerance, value + tolerance + 1):
                fits |= at.get(v, 0)
            missed = self.everything & ~fits
            three |= two & missed
            two |= one & missed
            one |= missed
        left = self.everything & ~three
        return self.equivalent.get(left & -left) == left


@lru_cache(maxsize=None)
def rule_space(arity, allowed):
    return RuleSpace(arity, allowed)
