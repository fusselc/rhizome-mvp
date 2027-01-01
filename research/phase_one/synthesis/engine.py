"""Factorial solver and fixed-DAG sessions. Only public data enters this module."""

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations
from time import process_time_ns

from genesis.contract.answer import ANSWER_SCHEMA
from genesis.contract.packet import validate_packet

from .reasoning import Law, RECORD, UNKNOWN, Work, combine, conflicts, trace
from .space import Counts, Index, Observation

CELLS = tuple(f"{bits:03b}" for bits in range(8))
CONTROLS = ("prefix", "greedy", "greedy_b", "view")


def fixed_order(states, groups, budget):
    price = {lid: len(s.unread) for lid, s in states.items()}
    ids = sorted(price)
    chosen = set(ids)
    if sum(price.values()) > budget:
        # Exhaustive set-union knapsack for Genesis's eight laws. For oversized
        # non-study inputs avoid exponential work and use cheapest-first.
        chosen = set()
        if len(ids) <= 12:
            best = None
            needs = [set(group) for group in groups.values()]
            for size in range(len(ids) + 1):
                for subset in combinations(ids, size):
                    cost = sum(price[lid] for lid in subset)
                    if cost > budget:
                        continue
                    union = set(subset)
                    key = (-sum(g <= union for g in needs),
                           -sum(len(g & union) for g in needs), cost, subset)
                    if best is None or key < best:
                        best, chosen = key, union
    frequency = Counter(r for g in groups.values() for source in g.values() for r in source)
    for lid in sorted(ids, key=lambda i: (i not in chosen, price[i], i)):
        for rid in sorted(states[lid].unread, key=lambda r: (-frequency[r], r)):
            yield lid, rid


def dynamic_choice(states, groups, labels, greedy):
    remaining = {i: len(s.unread) for i, s in states.items() if s.unread}
    demand, weight = Counter(), Counter()
    for q, group in groups.items():
        local = labels[q]
        if combine(local.values()) == UNKNOWN:
            pending = [i for i in group if local[i] == UNKNOWN and i in remaining]
        else:
            # A local taint still needs existence for every other touched law.
            pending = [i for i in group if not states[i].feasible and i in remaining]
        for lid in pending:
            weight[lid] += 1 / len(pending)
            demand.update(group[lid])
    if greedy:
        # Direct source demand, no fractional law votes.
        return min(((i, r) for i in remaining for r in states[i].unread),
                   key=lambda pair: (-demand[pair[1]], remaining[pair[0]], *pair))
    lid = min(remaining, key=lambda i: (-weight[i] / remaining[i], remaining[i], i))
    return lid, min(states[lid].unread, key=lambda r: (-demand[r], r))


def decisions(answer):
    """A change of witnesses alone does not revoke a proof of ambiguity."""
    result = dict(answer["records"])
    for section in ("claims", "laws"):
        for key, entry in answer[section].items():
            result[key] = entry.get("rule", entry["status"])
    return {key: value for key, value in result.items() if value != UNKNOWN}


@dataclass
class Report:
    answer: dict
    states: dict
    groups: dict
    withdrawn: dict
    preprocess_ns: int
    restored: dict

    def explain(self, key):
        """Inspectable proof inputs. Bit positions address Index.rules in order."""
        if key in self.answer["laws"]:
            scope = {key: ()}
            status = self.answer["laws"][key]["status"]
        elif key in self.answer["claims"]:
            status = self.answer["claims"][key]["status"]
            scope = self.groups.get(key, {})
        else:
            status = self.answer["records"][key]
            scope = {i: (key,) for i, s in self.states.items() if key in s.rows}
        kind = "insufficient evidence"
        if status != UNKNOWN:
            kind = "proven" if all(self.states[i].trusted for i in scope) else "conditional"
        result = {"kind": kind, "conclusion": status, "dependencies": {}}
        if status in ("contradictory", "tainted"):
            result["contradiction"] = True
        if key in self.answer["claims"]:
            result["paths"] = self.answer["claims"][key]["sources"]
        for lid, ids in scope.items():
            state = self.states[lid]
            counts = state.counts
            possible = state.outer
            # Rank only on paid checks. Even a unique leader might later lose.
            best = next((b & possible for b in counts.buckets if b & possible), 0)
            info = {
                "k": state.k,
                "sources": sorted(ids),
                "observations": tuple(state.rows[r] for r in sorted(state.rows)),
                "checked": sorted(counts.cells),
                "unread": sorted(state.unread),
                "conflicts": state.pairs,
                "reserved": state.reserved,
                "contradiction": not possible,
                "competing alternatives": possible,
                "guaranteed": state.inner,
            }
            if best and counts.cells:
                info["leading hypothesis"] = counts.index.witness(best)
                info["tied leaders"] = best.bit_count()
            if ids:
                info["joint verdict"] = state.local(ids)
            result["dependencies"][lid] = info
        return result


class Session:
    """An immutable public task and DAG with replaceable observations.

    By default there is no bound. Pass scenario=k for conditional diagnostics.
    The public adapter alone asks for trusted contract semantics.
    """

    def __init__(self, packet, policy="111", *, scenario=None, public=False):
        if policy not in CELLS + CONTROLS:
            raise ValueError("unknown policy")
        if public and scenario is not None:
            raise ValueError("cannot override a published bound")
        if public:
            validate_packet(packet)
            scenario = packet["task"]["max_faults_per_law"]
        if scenario is not None and (type(scenario) is not int or scenario < 0):
            raise ValueError("invalid fault scenario")
        self.k, self.public = scenario, public
        self.adaptive = policy.startswith("1") or policy == "view"
        self.greedy = policy in ("greedy", "greedy_b")
        self.partial = self.adaptive or self.greedy or policy == "prefix"
        self.constraints = (policy in CELLS and policy[1] == "1") or policy in ("view", "greedy_b")
        self.ledger = policy in CELLS and policy[2] == "1"
        self.view = policy == "view"
        self.packet = deepcopy(packet)
        self.started = False
        self.previous = {}
        self.retained = {}
        self.cached = {}
        self.prior_outer = {}
        start = process_time_ns()
        self.arity = {law["id"]: law["arity"] for law in packet["laws"]}
        self.index = {a: Index(a, packet["task"]["families"]) for a in sorted(set(self.arity.values()))}
        self.setup_ns = process_time_ns() - start
        self.predictions = sum(ix.predictions for ix in self.index.values())

    def _counts(self, lid, rows):
        counts = Counts(self.index[self.arity[lid]])
        if self.ledger and lid in self.retained:
            # Copy on write so that earlier reports remain auditable.
            old = self.retained[lid]
            counts.cells = old.cells.copy()
            counts.buckets = old.buckets.copy()
            counts.reconcile(rows)
        elif self.view:
            for rid, (row, mask) in self.cached.get(lid, {}).items():
                if rows.get(rid) == row:
                    counts.add(row, mask)
        return counts

    def run(self, records=None, limits=None):
        if self.public and (records is not None or limits is not None or self.started):
            raise ValueError("public session requires a fresh, unchanged packet")
        start = process_time_ns()
        self.started = True
        packet = self.packet
        rows = packet["records"] if records is None else records
        live = {r["id"]: Observation.read(r) for r in rows}
        if len(live) != len(rows):
            raise ValueError("duplicate observation")
        by_law = {lid: {} for lid in sorted(self.arity)}
        for rid, row in live.items():
            by_law[row.law][rid] = row
        work = Work(packet["limits"] if limits is None else limits)
        paths = trace(packet, live, work)
        groups = {}
        for q, sources in paths.items():
            group = defaultdict(list)
            for rid in sources:
                group[live[rid].law].append(rid)
            groups[q] = dict(group)

        states = {}
        for lid, subset in by_law.items():
            pairs = tuple(conflicts(subset, work)) if self.constraints else ()
            states[lid] = Law(subset, self._counts(lid, subset), pairs, self.k, self.public, self.partial)
        preprocess_ns = process_time_ns() - start
        dynamic = self.adaptive or self.greedy
        if dynamic:
            labels = {q: {i: states[i].local(ids) for i, ids in g.items()} for q, g in groups.items()}
        else:
            plan = fixed_order(states, groups, work.left["inference"])
        checks = min(work.left["inference"], sum(len(s.unread) for s in states.values()))
        for _ in range(checks):
            if dynamic:
                lid, rid = dynamic_choice(states, groups, labels, self.greedy)
            else:
                lid, rid = next(plan)
            states[lid].check(rid, work)
            if dynamic:
                for q, group in groups.items():
                    if lid in group:
                        labels[q][lid] = states[lid].local(group[lid])

        claims = {}
        for q in packet["queries"]:
            group = groups.get(q, {})
            status = UNKNOWN
            if group and all(states[i].feasible for i in group):
                status = combine([states[i].local(ids) for i, ids in group.items()])
            claims[q] = {"status": status, "sources": paths.get(q, {})}
        answer = {
            "schema": ANSWER_SCHEMA,
            "work": work.used,
            "laws": {i: s.verdict() for i, s in states.items()},
            "records": {r: RECORD[states[row.law].local((r,))] for r, row in live.items()},
            "claims": claims,
        }
        now = decisions(answer)
        withdrawn = {key: {"kind": "withdrawn", "prior": value}
                     for key, value in self.previous.items() if value != now.get(key)}
        self.previous = now
        restored = {}
        if self.ledger:
            self.retained = {i: s.counts for i, s in states.items()}
            restored = {i: s.outer & ~self.prior_outer.get(i, s.outer) for i, s in states.items()}
            self.prior_outer = {i: s.outer for i, s in states.items()}
        if self.view:
            self.cached = {i: s.counts.cells for i, s in states.items()}
        return Report(answer, states, groups, withdrawn, preprocess_ns, restored)
