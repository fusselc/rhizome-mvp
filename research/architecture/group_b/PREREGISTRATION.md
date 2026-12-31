# Research Group B: preregistration

Committed before any candidate architecture was written or run. Later changes go in the "Deviations" section of the report. This file is not edited after its first commit.

Base commit: `46864a70d0f878faa1649685ed2e93aa859f5ce1`.

## 1. Question

Rhizome's principles say that conflict is data, time is texture and knowledge must not be flattened. **What computational job should each of these do in Rhizome's core, and does any of them beat a competent conventional method that lacks it?**

At the base commit the answer is not encouraging. Conflict enters only as a *friction weight* that reorders an otherwise exact search, time is absent from the Genesis harness, and all systems keep every admissible rule, so plurality is never compared with a flattened alternative.

## 2. What I already knew

I had read all documents, source code and published reports at the base commit, including results on dev seeds 1 to 10. In particular:

- All six systems tie at full allowance. The plain table does the least inference work and is best at every tight allowance.
- Rhizome finds more contradictions than the plain graph at a 2 percent allowance (F1 0.674 against 0.436) but recovers fewer rules.
- The authors' own list names an untested explanation (R14): any system could search laws with clashing records first.

I had run only the existing test suite. I had not looked at any other research branch or pull request, and I will not.

## 3. Candidate roles

| Principle | Role at the base commit | Alternative tested here |
|---|---|---|
| Conflict as data | **Friction**: a weight that changes search order | **Constraint**: a clash proves that at least one record in it is false, which uses up part of the published fault bound |
| Time is texture | none | **Ledger**: keep the evidence that justified each exclusion, so that a retraction reopens only what depended on it |
| Do not flatten | all systems keep all admissible rules | compared with a system that keeps only the best-fitting rule |

### 3.1 Conflict as a constraint

A *site* is the set of records of one law at one input. The *minimum loss* of a site is its size minus the largest number of its records that a single value can satisfy. A site is *contested* if its minimum loss is above 0. Every rule disagrees with at least that many records there. So if the contested sites have total minimum loss `k`, an admissible rule can disagree with at most `2 - k` records elsewhere. The bound is exact logic, not a heuristic. If it were implemented wrongly, answers would become wrong, and the exactness gate would show it.

### 3.2 Ledger

All systems in the revision study group rules by every parameter except the last (a *prefix*), as the table baseline does. A *cell* is one record checked against one prefix. A prefix is *excluded* once the cells seen so far rule out every value of its last parameter.

| System | Remembers | On a new record | On a retraction |
|---|---|---|---|
| `recompute` | nothing | searches the law again | searches the law again |
| `live` | cells of prefixes still possible; forgets excluded ones | checks the surviving prefixes | searches the law again |
| `view` | every cell (incremental view maintenance, the standard database method) | checks every prefix | drops the record's cells |
| `ledger` | every cell it has checked, including those that justify exclusions | checks the surviving prefixes | drops the record's cells, resumes only the prefixes this reopens |

`live` is the ablation: it is the ledger without the reasons for exclusion.

True by construction, so not findings: `ledger` never uses more cells than `view`, and without retractions it uses exactly as many as `live`. What is open is the size of the difference and whether the bookkeeping costs more real time than it saves.

## 4. Study A: the role of conflict in a static world

Full factorial, 27 cells, on the Genesis task with its own scorer:

- **Core**: `table` (as published), `early` (the same table, but it stops a prefix as soon as no value of the last parameter can still reach the required votes), `graph` (as published, unweighted).
- **Law order**: `id`, `clash` (most clashing replicate pairs first), `cheap` (smallest prefixes times records first, a plain scheduling rule that ignores conflict).
- **Bound**: `flat` (as published), `reorder` (contested sites are examined last, bound unchanged), `constraint` (same order, bound tightened as in 3.1). `reorder` separates the logic from the change of order.

The six published systems run as references. Counting rules are those of the harness. Finding clashes is charged to traversal, one unit per replicate pair, as the harness does. Allowances: 100, 5, 2 and 1 percent of inference, with traversal at 100 percent.

| # | Hypothesis | Threshold | My prior |
|---|---|---|---|
| A1 | Rhizome's conflict advantage is only scheduling: `table/clash/flat` has pooled conflict F1 at least equal to `rhizome` | at each of 5, 2 and 1 percent | 95% |
| A2 | A plain scheduling rule recovers more laws than clash-first: `cheap` above `clash`, core `early`, bound `flat` | at each of 5, 2 and 1 percent | 80% |
| A3 | Clash-first still finds more contradictions than `cheap`, same cells | F1 at 2 percent | 65% |
| A4 | The published table is not the strongest baseline: `early` uses at least 20 percent less inference than `table` | pooled, 100 percent, `id/flat` | 75% |
| A5 | Conflict as a constraint saves at least 10 percent of inference on the `graph` core, against `reorder` and against `flat` | pooled, 100 percent, `id` | 60% |
| A6 | It saves at least 10 percent on the `early` core, against both | same | 25% |

## 5. Study B: revision over time

Each law of each world becomes a stream. Records arrive one at a time in random order. After each arrival past the third, one randomly chosen live record is retracted for good with probability `rho`. `rho` is 0, 0.1 (primary) and 0.3. After every event the system reports the law's status, its admissible rules and the label of every live record. Every report is compared with the private oracle run on the live records.

At the end comes an **audit**: for each live record, would the law's status, or its rule, change if that record were withdrawn? Audits do not change the state.

Costs: inference units (one per cell checked, as in the harness), CPU time, and the largest number of cells held.

| # | Hypothesis | Threshold | My prior |
|---|---|---|---|
| B1 | Standard incremental maintenance beats searching again: `view` uses at most half the inference of `recompute` | stream only, rho 0.1 | 85% |
| B2 | Laziness pays: `ledger` uses at most half the inference of `view` | stream only, rho 0.1 | 70% |
| B3 | Reasons for exclusion pay: `ledger` uses at most 80 percent of the inference of `live` | stream only, rho 0.1 | 75% |
| B4 | The saving is real time: `ledger` uses less CPU than each of the other three | stream plus audit, rho 0.1 | 55% |

Descriptive, no threshold: the share of retractions that bring back an excluded rule. This is what a computational meaning of the prototype's `RESURRECTS` edge would be.

## 6. Study C: the price of flattening, and of not flattening

Same streams, after each event with at least four live records. `flat` commits to the rule with the fewest disagreements (ties go to the first in the published order). `plural` commits only when all admissible rules agree. A commitment is right if it equals the hidden rule over the whole domain.

`plural` is never wrong here by construction, because the fault bound is true. The open question is the exchange rate.

| # | Hypothesis | Threshold | My prior |
|---|---|---|---|
| C1 | `flat` commits to a wrong rule in at least 25 percent of events | rho 0.1 | 70% |
| C2 | `plural` stays silent in at least 50 percent of events | rho 0.1 | 70% |

Also reported: how often `flat` is right while `plural` is silent. That is the information a strictly plural system withholds.

## 7. Selecting an architecture

A mechanism is recommended for Rhizome's core only if it passes all of these. They are fixed now and do not mention which mechanism I expect to win.

1. **Exact.** No disagreement with the scorer or oracle on any evaluation world at full allowance. One failure disqualifies.
2. **Beats the strongest rival without it.** At least 10 percent less pooled inference than the *best* tested system that lacks the mechanism, and the 95 percent interval of the ratio, from a bootstrap over worlds, stays below 1. A win over a weak baseline does not count.
3. **Real.** CPU time points the same way (pooled ratio below 1). Work units alone do not count, because every system reports its own.
4. **Caused by the mechanism.** The ablation (`reorder` in study A, `live` in study B) does not show the same saving: the mechanism beats its ablation by at least 5 percent.
5. **Simplest.** If two passing designs are within 10 percent of each other, the one with fewer mechanisms is chosen.

If nothing passes, the recommendation is a conventional core. Study C has no winner: it informs what the interface should show.

Hypotheses are judged on the pooled point estimate against the stated threshold. Every cell of every study is reported, whatever the outcome. Anything not listed above is labelled exploratory.

## 8. Data

- **Calibration:** dev seeds 1 to 10. My runner must reproduce the published totals for the six systems before anything else counts.
- **Development and debugging:** dev seeds 2001 to 2010. No result from them is reported as evidence.
- **Evaluation:** 40 dev worlds of the `baseline` profile. Their seeds are derived from the hash of the commit that freezes the candidate code: `int(sha256("group-b|" + commit + "|" + i)[:12], 16)` for i from 0 to 39. They cannot be known while the code is being written. If a bug forces a code change after evaluation, both runs are reported.
- No private or sealed world is generated. The harness forbids that until its protocol is approved.

The harness itself (`research/genesis/phase_zero`) is not modified.

## 9. What this cannot show

- It is a closed, finite, synthetic task with a true, published fault bound. Real sources come with no such bound, and the constraint in 3.1 depends on it.
- It says nothing about whether people reframe questions faster, which is how the README defines success.
- One author wrote the candidates and the comparison. Independent review is needed.
- Candidates run in one process, not in the harness's sandbox. They receive only the public packet or stream.
