# Preregistration: the challenger study

Committed before any candidate is implemented, run or timed. Changes after this commit go to
`DEVIATIONS.md` with a date and a reason. This file is not edited afterwards.

## 1. Question

Can a simpler conventional investigator match or beat the claimed benefits of adaptive
partial-proof reasoning, conflict constraints and reversible evidence management, given the same
public information and comparable computing conditions?

## 2. What we already knew

We are not blind. Before writing this we read the harness, and both completed studies with their
code, reports and numbers (Group A at `c72f98a`, Group B at `680bedd`). So:

- independence is independence of *design and code*. Nothing is copied, but the designs were made
  knowing what the other groups did;
- predictions about historical systems on their own cases are replications, and are marked so;
- no ongoing Phase One branch, pull request or result was listed, opened or searched for;
- the harness's own tests pass at the starting commit (186 run, 1 skipped). No other code was run
  except the public generator, to see that it takes under a second.

## 3. Candidates

Notation: `H` the rules, `n` records in a law, `K` the fault bound, `m(h)` misses of rule `h`.

**A. `counts`: a bit-sliced counting view.** One bit per rule. Each record becomes a bitmap of the
rules that match it, built from the published formulas and memoised on (input, value, tolerance).
The per-rule miss count is held as vertical bit planes. Adding a record is a ripple-carry add,
withdrawing it is a ripple-borrow subtract. `K` is applied when a question is asked, not when data
arrives. Labels are bitmap intersections. Expected strengths: one pass over the records, exact
withdrawal with no history, any `K` after the fact. Expected weakness: every operation is linear
in `|H|`.

**B. `consensus`: exhaustive minimal-subset consensus.** With at most `K` faults, `K + 1` disjoint
determining subsets must include a clean one. Solve each subset for its candidate rules and verify
candidates against all records, stopping at `K + 1` misses. Parameters the records cannot
determine are enumerated. Expected strengths: work does not grow with the range of additive
parameters, small memory. Expected weaknesses: degenerate inputs, no natural withdrawal.

**C. `sql`: an off-the-shelf engine.** Python's bundled `sqlite3`, in memory. A prediction table,
`GROUP BY rule HAVING COUNT(*) <= K`, a count table kept by triggers, and a recursive query for
sources. Expected strengths: no custom algorithm at all, standard view maintenance. Expected
weakness: constant factors.

Considered on paper and not built: an **ATMS, SAT or ASP encoding** with cardinality constraints.
No such solver ships with Python, the sandbox allows only the standard library, and an ATMS label
per rule would list sets of `n - K` records where one counter is enough.

### Selection rule

Calibration cases only: dev seeds 3001–3010 with the `baseline` profile, and one add/withdraw
stream per seed with a 10% withdrawal rate.

1. Gate: every law, record and claim label equals the official reference on every calibration
   case, and after every stream event. A candidate that fails and cannot be repaired is out.
2. Rank by the geometric mean of three ratios to the best candidate: CPU for the full solve, CPU
   per stream event, and peak traced memory. Lowest wins. All three numbers are published whoever
   wins.

The winner is developed into the full competitor: claims, tracing, budgeted scheduling, streams,
audits. The losers stay in the repository with their results.

### Scheduling arms under a record budget

Used only when the packet's inference allowance is below the number of records. One unit is
charged for each record checked against the rule set, as Group A charged it. Arms:

- `static`: a full reading order fixed from structure alone, before any value is used;
- `adaptive`: the next record is chosen from the current counts. Several scoring rules may be tried
  **on calibration seeds 3001–3010 only**. The choice, and every rule tried, is logged before the
  freeze;
- `adaptive+clash`: the same plus a conflict bound from replicated readings, charged to the
  traversal allowance (ablation for H4).

## 4. Hypotheses

`P` is our probability, stated now, that the prediction holds. H1, H2, H5 and H6 are confirmatory.
The rest are exploratory or descriptive.

| | Prediction | Fails if | P |
|---|---|---|---|
| **H1** exactness | All law, record and claim labels and source chains are correct on every full-allowance evaluation packet, and labels are correct after every stream event | one error | .97 |
| **H2** full-solve cost | Median external CPU at most 0.8 of the cheapest historical system that answers everything, and at most 0.25 after subtracting the cost of a process that reads and validates the packet and answers nothing. Peak RSS at most 1 MiB above the smallest historical system | any part misses | .80 |
| **H3** adaptive proof under physical cost | With everything warm, a *complete* solve by the competitor uses less CPU than Group A's Frontier uses at its 25% allowance | not less | .90 |
| **H4** conflict bound is a substitute | In the competitor, adding a conflict bound changes full-solve CPU by no less than −2% (it does not save), and raises budgeted claim coverage by less than 3 points | either misses | .75 |
| **H5** ledger | On identical streams the competitor is exact, uses at most 0.5 of the ledger's CPU excluding reports, and at most 0.25 of its traced memory at the end of the stream | any part misses | .85 |
| **H6** budgeted coverage | Queried-claim coverage of the `adaptive` arm is no more than 2 points below Group A's Frontier, pooled over the stress cases (lower end of the 95% interval above −2) | lower end at or below −2 | .60 |
| H6s | and higher than Frontier (interval above 0) | interval includes 0 | .35 |
| **H7** adaptivity | The `static` arm closes at least half of the gap between Group A's Prefix and Frontier | less than half | .50 |
| **H8** partial proof costs knowledge | Frontier has lower law coverage than Prefix (replication), and is not better than Prefix on claims that were not queried | either misses | .80 |
| **H9** unknown fault bound | With one more fault than assumed, strict semantics gives wrong definite record labels at a rate above 5%, and the "no rule fits" alarm fires in under half of the laws | either misses | .80 |
| **H10** copied evidence | One wrong source copied three times excludes the true rule in every case, and gives some wrong definite label in at least half of the laws; counting misses per source instead of per record removes at least 95% of the wrong labels | any part misses | .80 |
| **H11** abstention | Among records strict semantics leaves undetermined, a posterior threshold answers at least 25% with at most 5% wrong | not reached at any threshold | .60 |
| **H12** graph cost | On derivation graphs with 2,000 or more claims, source tracing by the weighted graph search uses at least 5 times the CPU of shared reachability sets | less than 5 | .80 |
| **H13** withdrawal | After one record that a partial proof used is withdrawn, at least 1% of the cached claim verdicts are wrong if nothing is rechecked; withdrawing a *known* fault while keeping `K` fixed reopens at least 10% of the settled laws it touches | either misses | .65 |
| **H14** our own limit | Cost of `counts` grows linearly with `|H|`, and there is a hypothesis-space size at which `consensus` is faster, within 64 times the published size | no crossover | .70 |

H9, H10 and H11 are judged against the *actual* hidden rule in our own synthetic cases, because the
official reference defines "undetermined" and assumes the bound holds.

## 5. Experiments

**Evaluation cases.** After the code is frozen in a commit `F`, evaluation seeds are
`int(sha256("challenger|" + F + "|" + i).hexdigest()[:12], 16)` for `i = 0..29`, used as
`generate(f"dev:{seed}", profile)`. These are public development worlds from the unmodified
generator. No sealed world is generated. No seed is dropped or replaced.

**E-full** (H1, H2). 30 seeds × `baseline`. All seven official systems, Group A's Frontier,
Prefix and Plan, Group B's static cells, the competitor, and a floor process that validates the
packet and answers "unresolved". Official sandbox, one process at a time, five repeats,
interleaved order. Also a *warm* measure: one process solves all worlds, with every cache the
historical systems can use (`prefixes`, `signature`) switched on for them.

**E-budget** (H3, H4, H6, H7, H8). 30 seeds × Group A's five stress profiles × caps of 25, 50 and
75% of the record count, traversal allowance unchanged. Coverage is correct resolved items over
all items, pooled. Held-out claims are those present in the packet but not queried; a system gets
credit for one if its published record labels prove it (some source contradictory, or all sources
consistent). The same rule is applied to every system's output.

**E-settle.** Records the adaptive arm must read before every queried claim is settled, and the
price per record at which its scheduling overhead pays for itself.

**E-stream** (H5). Group B's own stream generator, loaded from its commit, on evaluation seeds at
withdrawal rates 0, 10 and 30%. Systems: Group B's recompute, live, view and ledger, and the
competitor. Separate runs for CPU and for traced memory. Plus growth with `n` from 10 to 160.

**E-limits** (H9–H14). Our own case builders, validated by `genesis.contract`, with the eight
conditions of the brief: partial proof, unknown bound, dependency cost, memory, abstention, graph
cost, correlation, withdrawal. Case seeds `limits|<experiment>|<i>`, sizes fixed in the frozen
code.

## 6. Measures

*Correctness:* label accuracy by kind, and wrong definite answers counted separately from missing
ones. *Coverage and abstention:* resolved share; undetermined, indeterminate and unresolved kept
apart. *Traceability:* exact source sets and valid chains, by the official scorer.
*Physical cost:* CPU and peak RSS from the sandbox's `wait4`; in-process CPU from
`time.process_time`; memory from `tracemalloc`. *Preprocessing:* time to build any index, always
included in cold figures and shown apart. *Revision:* CPU, memory and units per event.
*Logical units* are self-reported and are never mixed with physical costs in one figure. For the
competitor we publish both the unit Group A used (one per record against the rule set) and the
unit the frozen `table` uses (one per record per partial rule).

**Budgeted results are exploratory.** The inference allowance is kept by each system for itself. A
bitmap check and a partial-rule check are both "one unit" and differ by orders of magnitude in
cost. H6–H8 compare schedulers under one accounting convention. They do not show that anything is
cheaper.

Intervals: 95% percentile bootstrap, 10,000 resamples, resampling seeds as clusters, fixed random
seed. Timing ratios are ratios of per-packet medians, then the median over packets.

## 7. Fairness commitments

- Historical systems run from their own commits, unmodified, loaded at run time.
- They get the caches they could have had. If a cheap conventional fix makes a historical system
  much faster, we report the fixed version next to the original.
- The competitor ships no precomputed index. What it builds, it pays for.
- Favourable and unfavourable results go in the same tables.
- The competitor's own failure region is an experiment (H14), not a footnote.

## 8. When we reject our own challenge

- H1 fails and the cause is the design: the competitor is withdrawn.
- H2 fails: we do not claim a cost advantage for full solves.
- H5 fails: the ledger keeps its claim on revision.
- H6 fails: adaptive partial proof keeps its claim on budgeted coverage, and we say so.
- H4 fails because the bound helps: the constraint has value independent of representation.

## 9. Rejection criteria for the integrated architecture

Fixed now, applied in `REPORT.md`, refined into standing rules in `REJECTION-CRITERIA.md`.

| Evidence | Decision |
|---|---|
| H5 holds | **Remove the ledger** for tasks whose state is a count |
| H4 holds | **Remove the conflict bound** wherever a record is evaluated against all rules at once |
| H6 holds | Adaptive proof is **not specific to Rhizome**: a conventional scheduler does it |
| H7 also holds | **Remove adaptivity**, keep a fixed order |
| H12 holds and no correctness or coverage gain from edge weights | **Replace the graph** with reachability sets |
| H1 and H2 hold, and at least two of H4, H5, H6 | **Adopt the competitor** as the baseline every later claim must beat |
| H1, H2, H4, H5 and H6 all hold | **Abandon the current hypothesis** that the integration has a computational advantage on this task class. It may be re-posed for a class where the state is not a count |
| H6 fails with Frontier ahead by more than 2 points, or H5 fails | **Continue development** of that mechanism, measured against the competitor |

Nothing here can show that Rhizome fails on other tasks. The scope is the Genesis task family.
