# Rejection criteria for the integrated Rhizome architecture

Standing rules, meant to be applied by people who do not know us to results we have not seen. They
extend section 9 of `PREREGISTRATION.md`, which stays as it was. The rules were written after the
evaluation code was frozen and before we opened any result on the evaluation seeds. The last
section, "Where things stand", was added afterwards.

"Rhizome" here means the integration of adaptive partial proof, conflict bounds and a reversible
evidence ledger over an evidence graph.

## A. What a result needs before it can count, for or against

A claim that misses one of these is not wrong. It is not yet evidence.

1. **Exact.** No wrong definite answer on any packet and after any event, judged by the official
   reference. One error suspends the claim until it is explained.
2. **Measured from outside.** CPU and memory come from the runner, not from the system. Logical
   units may be shown, with their price in CPU beside them, and never as a saving on their own.
3. **Enforced from outside.** Coverage under an allowance is exploratory until something other than
   the system under test meters and stops it.
4. **Against the cheapest conventional version of the same part**, with the same information, the
   same caches and the same tuning effort. Beating the project's own earlier baseline is not enough.
5. **Predicted.** Criteria are committed first, and seeds are derived from the commit that freezes
   the code.
6. **Complete.** All systems and all seeds are reported, including the ones that embarrass the
   author.

## B. Rules for single mechanisms

"Points" are percentage points of queried-claim coverage. "Interval" is the 95% interval with worlds
as clusters.

| Mechanism | Keep it when | Remove or replace it when |
|---|---|---|
| **Adaptive partial proof** | It beats the best conventional scheduler at the same number of records by an interval that lies wholly above 2 points, **or** it is the cheapest scheduler for a task where a record costs more to obtain than the measured break-even price | A conventional scheduler matches it (interval reaches down to 0 or below): call it scheduling and use the simpler one. A *fixed* order recovers at least half of the gain over the plain prefix: drop adaptivity altogether |
| **Conflict bound** | Switching it on saves at least 10% of total external CPU, or adds at least 3 points, in the *best* representation available for the task | It saves less than that once a record is evaluated against all rules at once. Savings that exist only inside a slower representation do not count |
| **Reversible ledger** | The task's state cannot be undone from its own value and the withdrawn item (test: give an insertion whose inverse is not a function of the two), **or** the ledger beats counting by at least 2 times in CPU or memory at the workload's real mix of events, reports and audits | The state is a count, a sum or any other group-valued aggregate, and counting is at least 2 times cheaper on that mix |
| **Cached partial proofs** | Every cached verdict names the evidence it rests on and is rechecked when any of it is withdrawn, with zero stale verdicts in test | Any stale verdict survives a withdrawal. This is a correctness failure and is not traded against speed |
| **Evidence graph** | Some edge weight, edge type or path changes an answer, or graph search is at least as cheap as shared reachability on the same output | Edge weights change no answer and tracing costs more than reachability sets: replace the graph, keep the derivation links as data |
| **Plural commitment and abstention** | The system publishes its coverage and error at several thresholds, and strict unanimity is chosen for a stated cost of error | Abstention is reported as a virtue without the coverage it cost |
| **The fault bound** | The bound comes with a reason, the unit of fault is the *source*, and behaviour at one fault more than assumed is measured | Confidence is claimed under an assumed bound that was never tested one step beyond |

## C. Rules for the integration

Integration is a claim of its own. It needs more than parts that work.

**Continue development** when a complete ablation (every mechanism on and off, all combinations)
shows that the whole beats the best conventional competitor by at least 10% external CPU at equal
coverage, or by an interval above 2 points at equal external cost, *and* that no mechanism can be
removed without losing at least half of that margin.

**Remove an individual mechanism** when its rule in section B says so, or when the ablation shows
that the system without it is as good within the interval. Removing one does not need the others to
fail.

**Replace the graph representation** when the graph row in section B is met. This decision is
independent of all others: none of the three mechanisms needs a weighted graph.

**Adopt the conventional competitor** as the baseline, and as the implementation for the current
task, when it is exact, costs at most 0.8 of the cheapest historical system in external CPU *and* at
most 0.25 of it above the floor process, with no more than 1 MiB of extra memory, and ties or beats
at least two of the three mechanisms. Adoption says what to build on. It does not by itself refute
Rhizome on another task. (The first version of this file left out the 0.25. See `DEVIATIONS.md`.)

**Abandon the current hypothesis** ("integrating these mechanisms gives a computational advantage on
bounded-fault rule induction") when the competitor is exact and cheaper and all three mechanisms
fail their rows. It is also abandoned, whatever the parts do, if two successive preregistered
studies fail to reach the margin above against the competitor.

**Do not abandon the programme** on Genesis results alone. Genesis has a small finite rule space,
free records, hard constraints and a state that is a count. Every one of those favours the
conventional design.

## D. Where a fair second trial should be held

A task on which the integration could win, and a conventional counting design should lose, has most
of these. A follow-up that has none of them repeats this study.

1. **Records cost something.** More per record than the break-even price measured here, and
   enforced by the runner.
2. **The state is not a count.** Undoing a record needs to know why something was concluded, as
   with a minimum, a closure under deletion, or a default rule.
3. **The rules cannot be listed.** Too many for one bit each, at least 1,000 times the published
   space, or without a closed form.
4. **Faults come from sources**, some of them copied, with no given bound.
5. **Withdrawals hit cached partial proofs**, so the cost of keeping certificates valid is part of
   the score.

Prediction to beat: on a task with property 1 only, a conventional scheduler over counts will still
tie with Rhizome.

## Where things stand

Added after the evaluation. "Plan" is the decision table in section 9 of `PREREGISTRATION.md`, and it
governs this study. "Standing" is this file. Numbers and their limits are in `REPORT.md`.

| Decision | Plan | Standing | Why |
|---|---|---|---|
| Remove the reversible ledger | **met** | **met**, except for workloads that list every admissible rule after every event | Counting applies events in 0.08 to 0.14 of the CPU and 0.16 of the memory. On full listings the ledger is faster, by 1.16 to 1.26 times |
| Remove the conflict bound | **met** | **met** | Saves no CPU in our representation. Adds 1.0 point of coverage, real but below 3 |
| Call adaptive partial proof conventional scheduling | **met** | **met** | A conventional scheduler is 2.8 points ahead of Frontier at equal records |
| Remove adaptivity as well | not met | not met | Our best fixed order recovers 8% of the gain. Adaptivity is worth having when records cost something |
| Replace the graph | not met | **met** | The plan asked for 5 times the cost at every size from 2,000 claims and got 4.9 and 7.5 against sets only. For the same output it is about 2 times. Weights changed no answer |
| Adopt the competitor | not met | not met | H2 fails: 0.37 above the floor, where 0.25 was required |
| Abandon the current hypothesis | not met | not met | Needs the row above |
| Continue development of the integration | not met | not met | No integrated system and no complete ablation exist to judge |
