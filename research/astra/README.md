# Astra | Can Rhizome make better decisions under limited work?

Research Group A · Independent exploratory study · Public development data only

[Initial protocol](PREREGISTRATION.md) · [Expanded protocol](SUPPLEMENT.md) ·
[Mathematical specification](METHODS.md) · [Numeric appendix](results/SUMMARY.md) ·
[Reproduction](REPRODUCE.md)

**Finding.** A query can have a provable answer long before we have
identified the laws behind all its sources. Checking individual records
and redirecting work after each proof resolved **65.95%** of queries under
stress, against **52.75%** for the strongest matched static strategy. The
gain came with lower coverage of laws and records. Advance this idea for
a query-focused replication. Keep the graph for provenance and review.
These experiments give no basis for treating fixed tension as a general
measure of the value of evidence.

![Mean query and law coverage in stress cases](results/coverage.png)

## Why change the architecture?

[Rhizome's original pilot](../../docs/architecture.md) keeps disagreement,
method, provenance and time visible to a human reader. Those are defensible
**representation** choices. It also uses fixed tension values to favor some
links in a walk. The choice to give a CONTESTS edge 0.9 and a REFINES edge
0.1 is a hypothesis about attention. Nothing in those values estimates
whether reading an observation will resolve an uncertainty.

[Genesis Phase Zero](../genesis/phase_zero/README.md) makes this question
testable in a narrower setting. The frozen Rhizome investigator infers
contest from incompatible replicate intervals. Its graph core uses tension
to select anchors, order checks and price paths. It actually penalizes
entering a tense node in the path search, while the pilot favors high
tension. A universal claim about the effect of tension would conflate
different objectives.

Astra asks three separable questions.

1. Can a finite set of possible explanations be checked more efficiently?
2. Does knowing which queries share evidence improve the order of checks?
3. Can a query be proved while some of its source laws remain ambiguous
   or incompletely checked?

The [candidate ranking](SUPPLEMENT.md) gives the reasons for implementing
these three ideas and deferring revision tracking, active measurement and
rule synthesis. No learned model was trained or evaluated.

## How the comparison works

The specified base is `46864a70d0f878faa1649685ed2e93aa859f5ce1`.
The first commit `348537e` defined the initial hypotheses and rules. The
expanded brief led to `134e716` before any candidate performance measurement.
The investigator and runner were fixed in `edc1235`. All work is confined
to this directory. The original backend, investigators, contract, scorer
and corpora are unchanged. The study uses no other research branch.

* **Stock checks** use ten public development seeds apiece at baseline,
  1% inference, 2% traversal and zero work. Both kinds of allowance are
  separate. The published full inference allowance scales with the number
  of parameter tuples per law.
* **Stress cases** use those same seed numbers in five profiles. Each
  budget buys checks for 25%, 50% or 75% of the records, rounded down.
  These are deliberately smaller than the stock inference allowances.
  There are 150 paired conditions. Reused seeds, common records and three
  caps per world make the observations dependent.
* **Primary outcome** is mean correct query coverage. Every query counts,
  including abstentions. A decision must have the complete source set, one
  valid chain per source and the right status. Law coverage requires correct
  witnesses. A status of indeterminate is a proved result. Unresolved means
  the solver abstained.
* **Controls** include the six frozen systems. Within Astra, every policy
  uses the same grouped rule checks and breadth-first traces. Cheap chooses
  small laws, Popular buys static query incidence per record, and Plan
  exhaustively maximizes the number of queries whose dependencies fit.
  Prefix adds partial proofs and spends leftover checks in static order.
  Prefix is a particularly important control for the benefit of adaptation.
* **Proposed policies** include Adaptive, which reprioritizes after each
  completed law, and Frontier, which can switch after each record when a
  local proof changes a query's needs. Shuffled scrambles law priorities,
  Wait postpones taint decisions and Masked hides conclusions that depend
  on unfinished laws while preserving Frontier's choices.

## Original pilot

The seed contains five ideas and four edges. Only the Everett node has
both a raw quote and provenance. The [pilot experiment](pilot.py) takes
the snapshot at each of five birth years and enumerates all walk outcomes
using the real store method. The original method has no year argument.
Supplying a filtered store is necessary to ask the historical question.
All tested snapshots respected node and edge dates. The study did not
test Neo4j or claim that a current credibility tier was known historically.

Each row below averages 15 origin/year cases. Numbers are probabilities in
percent, except for the last column where the original score ranges from
zero to one. A missing result contributes zero. The two numbers in each
pair refer to original tension weighting and uniform choice, respectively.

| Step limit | Cited endpoint | Opposite method | Citation reachable by BFS | Mean discovery score |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 40.78 / 36.67 | 77.38 / 74.44 | 46.67 | 0.933 / 0.933 |
| 2 | 31.37 / 30.00 | 47.66 / 50.56 | 66.67 | 0.786 / 0.761 |
| 4 | 18.04 / 16.67 | 47.66 / 47.22 | 66.67 | 0.464 / 0.447 |
| All | 30.07 / 27.78 | 57.57 / 57.41 | 60.00 | 0.728 / 0.714 |

The direction of the method-crossing effect reverses at two steps. The
original walk always continues if it can. It can step off the only cited
node. At Bohr in 1964 the one-step chance of reaching Everett is 12/17
under the original weights and 1/2 uniformly. This follows directly from
the two available edge types and the 0.3 offset. It tells us little about
how well the citations support either interpretation.

The BFS column is a reachability bound using a goal predicate and a
different search cost. Over all settings it expanded 1.51 nodes on average.
The original and uniform walks took 1.45 and 1.41 steps respectively.
An expansion can examine many edges. Calling BFS faster would require a
different measurement. The pilot's discovery score measures path length
divided by the requested maximum. Human discovery remains unmeasured.
[Grover and Leskovec (2016)](https://scispace.com/papers/node2vec-scalable-feature-learning-for-networks-yhhqueundw)
use biased walks to learn network representations. Their objective gives
no reason to assume a longer walk produces a more useful citation.
[All exact pilot probabilities](pilot.csv) are included.

## Genesis results

All 2,850 first runs passed budget, answer and evidence checks. The
1,710 fresh-process Astra replays matched byte for byte. No resolved item
was wrong under the supplied scorer. A policy can still do poorly by
abstaining. At full allowances every system resolved everything. At zero
allowances every system abstained.

### What changed under the published allowances?

| Stock condition | Frozen Rhizome | Frozen shuffled | Ordinary graph | Table | Symbolic | All Astra policies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% inference | 7.38% | 15.00% | 5.71% | 16.67% | 11.43% | 100% |
| 2% traversal | 0% | 0% | 39.05% | 39.05% | 27.38% | 39.05% |

These are mean correct query percentages. The frozen degree-only graph
reached 9.76% and 0% respectively. Under limited traversal all systems
finished all laws. The weighted variants spent the allowance without
returning a complete trace. Even shuffled weights and degree alone share
that failure. This implicates the common preprocessing cost. It does not
isolate a causal effect of the precise numerical tensions.

**Compilation failed the engineering criterion.** Every compiled policy,
including Cheap, saturated the 1% profile. The mean full-budget inference
charge fell from 14,784.4 for Table to 97.3 for Cheap. A bitmap operation
can check one record against an entire group. The contract charges it once
and excludes construction of the prediction index. This explains how a
large logical gain can coexist with a physical loss. Cheap took median
196 ms CPU and 17,920 KiB peak RSS at full allowance. The best original
medians were 84 ms and 9,728 KiB. Memory passed the twofold cap at 1.84×,
CPU failed at 2.33×. Even with zero work Cheap incurred 192 ms median CPU.
The cold solver eagerly compiles the public space. The study makes no
speedup claim. A conventional system can adopt exactly the same index.

### What changed when even a single pass was unaffordable?

All six frozen implementations traced all queries and decided none at
these extra-low caps. That floor makes them poor discriminators here.
The relevant comparisons share the compiled representation and the trace
procedure. Each case has 42 queries. Differences below use the unrounded
packet means. A win means strictly more correct queries on the same input.

| Comparison | Difference in percentage points | Wins / ties / losses | Winning seed means |
| --- | ---: | ---: | ---: |
| Adaptive minus Popular | +2.41 | 49 / 94 / 7 | 10 of 10 |
| Adaptive minus Plan | −1.14 | 25 / 79 / 46 | 2 of 10 |
| Frontier minus Plan | +13.92 | 132 / 9 / 9 | 10 of 10 |
| Frontier minus Prefix | +13.21 | 131 / 9 / 10 | 10 of 10 |
| Frontier minus Adaptive | +15.06 | 139 / 8 / 3 | 10 of 10 |

**Whole-law adaptation failed its selection rule.** It beat Cheap by
22.10 points and Shuffled by 18.35, but the gain over static popularity
fell below the five-point minimum. Prefer Popular among the first protocol's
simple options. The exact planner also beat Adaptive on average.

**Frontier cleared its three comparisons.** Its gains exceeded five
points and eight positive seed means against each comparator. It settled
4,155 of 6,300 query instances versus 3,323 for Prefix at identical paid
inference and traversal counts on every case. The gain was 621 additional
sound, 124 tainted and 87 indeterminate judgments in aggregate. Most of
the extra answers were ordinary positive verifications. Frontier's median
CPU was 205 ms against 201 ms for Prefix. Median wall time was 269 ms
for each and median peak RSS was 17,920 KiB for each.

**The objective matters.** Frontier classified 33.75% of laws and 43.77%
of records against Prefix's 48.58% and 47.98%. At the smallest cap on
seed 9 in open-common, Prefix decided 16 claims while Frontier decided
eight. A researcher trying to recover laws should not select a policy by
query coverage alone.

### What else could explain the gain?

* **Answering early.** Adaptive minus Wait was +7.49 points overall, zero
  with no faults, +11.67 with maximum faults and +17.70 in deep chains.
  Waiting also changes subsequent choices. This contrast includes both
  admission of proofs and scheduling feedback.
* **Partial evidence.** Hiding all conclusions from unfinished laws while
  keeping Frontier's choices reduced query coverage from 65.95% to 14.84%.
  This large gap measures what that particular schedule depends on.
  Adding residual checks and partial proofs to a static plan gained only
  0.71 points. Frontier also changes within-law order and switches between
  laws. The experiment cannot assign its advantage uniquely to one of those
  two actions. The no-fault cases still favor Frontier over Prefix at every
  cap, so finding contradictions alone is insufficient as an explanation.
* **A better whole-law order.** The [secondary calculation](DIAGNOSTIC.md)
  was specified after seeing the first five seeds. Even granting a planner
  advance knowledge of all taint opportunities, the best complete-law
  subset averaged 54.02%. Frontier exceeded this bound on 128 cases,
  tied on ten and fell below on twelve. At the 25%, 50% and 75% caps its
  average margins were +3.95, +13.52 and +18.33 points. This rules out
  ordering complete laws as a sufficient explanation within that cost
  model. Other record-level policies could still match or beat Frontier.
* **Repeated inputs.** Baseline and open-common produced identical bytes on
  seed 6 at each cap. A post hoc check giving the 147 distinct stress
  packets equal weight yields 65.94% for Frontier and 52.66% for Prefix.
  Repeated structures across the other packets remain a limitation.
* **Value shortcuts and costs.** Scheduling uses query incidence, price and
  proved outcomes. It never guesses a label from a value distribution. The
  generator can still favor patterns that are unusually easy to certify.
  Group widths, index creation, priority computation and mask intersections
  have unequal physical costs despite similar or zero logical charges.
  Timings include cold starts and some concurrent verification work.
  They are descriptive observations on one machine.

## Recommendation

Keep the graph as the record of what was cited, challenged and revised.
For a bounded formal question, give an independent solver explicit
assumptions and let it return a witness, the supporting paths and any
remaining uncertainty. Separate the priority of the next evidence check
from the editorial strength of an edge. The latter remains useful context
for a reader. A historical critique is not itself a failed measurement.

Replicate Frontier against additional record-level constraint solvers
under equal CPU and memory, varying rule-space size and accounting for
index construction. Require separate minimum coverage for laws and records
if the task includes discovery. In the pilot, test a dated evidence audit
with human judgments of relevance before changing navigation defaults.
The fixed finite grammar, two-fault promise and independent laws do not
transfer automatically to historical scholarship. The pilot has one
explicitly cited endpoint and no human outcomes.

The evidence supports a change in the unit of work for this particular
query task. It does not establish a new general reasoning algorithm or a
validated production improvement. These are exploratory development runs
outside the official six-system manifest. No sealed evaluation was created.
