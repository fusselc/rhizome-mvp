# Report: can conventional methods explain Rhizome's gains?

Independent challenger group, Genesis Phase 1C. Evaluation on 30 public development worlds whose
seeds come from the freeze commit `9b1653b`. All numbers are in `results/tables.md` and
`results/verdicts.json`. Brackets are 95% intervals with worlds as clusters.

## Short answer

**Mostly yes, but our own challenge falls short of the bar we set for replacing the architecture.**

- **Ledger.** Counting replaces it on this task. It applies evidence changes in about a tenth of the
  CPU (0.08 to 0.14) and holds 0.16 of the memory, with no error in 9,867 reports. The ledger stays
  faster, by 1.16 to 1.26 times, when every admissible rule is listed after every event.
- **Conflict bound.** It saves no CPU once a record is checked against all rules at once. It still
  adds 1.0 point (0.6 to 1.4) of claim coverage under a record budget.
- **Adaptive partial proof.** The idea holds up. It does not need Rhizome: an ordinary scheduler
  answers 2.8 points (1.8 to 3.8) more queried claims than Group A's Frontier at the same number of
  records. It also spends about 6 times Frontier's CPU doing so, once Frontier's index is warm.
- **Cost of a full solve.** Started cold, the competitor takes 0.74 (0.72 to 0.75) of the CPU of the
  cheapest historical system. Above the unavoidable start-up cost the ratio is 0.37, and we had
  required 0.25, so **H2 fails**. Once Group A's index is compiled and kept, its plain full solve is
  **4.6 times faster than ours**.
- By the criteria fixed in advance, two mechanisms should go, one should be renamed, and neither
  "adopt the competitor" nor "abandon the hypothesis" is triggered.

**What we did not test: the integrated architecture.** No integrated system was in the material we
were allowed to read. We tested its parts. Nothing here measures synergy between them, for or
against.

## What was compared

The competitor keeps, for every rule, the number of records it misses. Counts are bit slices over
the whole rule space, so adding a record is one addition on big integers and withdrawing it is one
subtraction. A scheduler built on greedy set cover chooses records when there is a budget. It was
chosen from three candidates on calibration seeds by a rule fixed beforehand (`CALIBRATION.md`), and
the choice was confirmed on the frozen code:

| Candidate | Errors | Full solve, CPU ms | Per event, CPU ms | Peak KiB | Score |
|---|---:|---:|---:|---:|---:|
| **counts**: bit-sliced miss counts | 0 | 4.9 | 0.056 | 147 | **1.19** |
| consensus: candidates from minimal subsets | 0 | 6.7 | 1.39 | 87 | 3.23 |
| sql: indexed tables and `GROUP BY` in SQLite | 0 | 202 | 31.0 | 4,198 | 103 |

Without withdrawals, `consensus` is close and needs less memory.

The opponents are the seven official systems, Group A's policies and Group B's static and streaming
systems. Each runs unmodified from its own commit.

## Hypotheses

Confirmatory hypotheses in bold. `P` is the probability we gave beforehand.

| | P | Outcome | Evidence |
|---|---:|---|---|
| **H1** exact | .97 | holds | 30 of 30 packets complete, 0 wrong. 0 disagreements with the oracle in 9,867 stream reports |
| **H2** full-solve cost | .80 | **fails** | 0.74 of the cheapest in total (≤ 0.8 needed, met). 0.37 (0.35 to 0.41) above the floor (≤ 0.25 needed, missed). Memory +0.1 MiB, met |
| H3 full solve cheaper than Frontier at 25% | .90 | **fails** | 2.44 against 1.71 ms, ratio 1.43 (1.36 to 1.49). Held as frozen (0.02) because Frontier was denied its index. See below |
| H4 conflict bound is a substitute | .75 | holds | Full-solve CPU +1.5% warm, +8% cold. Coverage +1.0 point, below the 3 we set |
| **H5** ledger | .85 | holds | CPU 0.14, 0.13, 0.08 at 0, 10, 30% withdrawals. Memory 0.16. 0 errors |
| **H6** not behind Frontier | .60 | holds | +2.8 points (1.8 to 3.8) |
| H6s ahead of Frontier | .35 | holds | as above |
| H7 a fixed order gets half the gain | .50 | **fails** | It gets 8% (3 to 12) |
| H8 partial proof costs knowledge | .80 | **fails** | Laws −14.2 points (−15.9 to −12.4), as predicted. Claims not queried **+4.4** points, against prediction |
| H9 one extra fault misleads silently | .80 | **fails** | 8.5% of definite labels wrong, as predicted. But the "no rule fits" alarm fires in 97% of laws |
| H10 copied evidence misleads | .80 | **fails** | The true rule is always excluded, but only 3.5% of laws get a wrong label. The alarm catches the rest |
| H11 strict abstention is excessive | .60 | holds | A posterior threshold answers all open records with 2.5% wrong |
| H12 graph search ≥ 5 times reachability | .80 | **fails** | 4.9 times at 2,000 claims, 7.5 at 5,000, against sets only. About 2 times for the same output |
| H13 withdrawal breaks cached proofs | .65 | holds | 1.9% (1.6 to 2.3) of cached verdicts go wrong. 59% (47 to 72) of settled laws reopen |
| H14 `consensus` overtakes at scale | .70 | **fails** | No crossover up to 64 times the rule space. Cost is close to linear (exponent 0.95) |

Eight of fifteen failed. Seven of those eight (all but H14) were claims for us or against Rhizome
that turned out too strong.

## Budgeted reading

Pooled over five profiles and allowances of 25, 50 and 75% of the records.

| System | Queried claims % | Laws % | Records % | Claims not queried % |
|---|---:|---:|---:|---:|
| **competitor, adaptive** | **66.4** | 35.2 | 47.8 | 55.2 |
| competitor, adaptive with conflict bound | 67.3 | 36.3 | 48.0 | 55.7 |
| competitor, fixed order | 52.1 | 46.6 | 47.8 | 48.6 |
| Group A Frontier | 63.6 | 33.4 | 44.5 | 52.9 |
| Group A Prefix | 51.2 | 47.6 | 48.0 | 48.5 |
| Group A Plan | 50.3 | 47.0 | 47.1 | 47.6 |

Four things qualify this table.

1. **Our adaptive arm is the same idea as Frontier**, with a different scheduler. So H6 says that
   adaptive partial proof is ordinary scheduling over certain answers. It does not say that the idea
   has no value. H7 says that it has a lot: our fixed orders came nowhere near it.
2. **The lead is uneven.** It is largest in worlds without faults (5.5, 8.7 and 3.4 points at 25, 50
   and 75%) and about 1 point with the most faults. With deep chains at 25%, Frontier is 1.3 points
   ahead.
3. **Reading less costs more CPU, not less.** At 25% of the records the competitor spends 10.6 ms
   against 2.4 ms for reading everything. Group A shows the same with a warm index: 1.7 ms for
   Frontier at 25%, 0.54 ms for everything. To settle every query our scheduler can skip 21 to 32% of
   the records, which pays only if a record costs more than **0.6 to 1.1 ms** to obtain. Frontier's
   scheduling is cheaper, so its threshold should be lower. We did not measure it. In Genesis records
   are free. Stopping there also gives up 34 to 59% of the laws.
4. **The unit decides the winner.** Above, a check against the whole rule set is one unit. Priced the
   way the official `table` system pays (one unit per partial rule), the order reverses:

| Claims % at a share of the official allowance | 1% | 2% | 5% |
|---|---:|---:|---:|
| Group B, early exit with conflict bound | 40.9 | **100** | 100 |
| official `table` | 19.8 | 64.0 | 100 |
| competitor, adaptive | 20.4 | 49.4 | 99.8 |

Group B's search needs about a third of our checks in that unit and five to six times our CPU (12.0
to 14.4 ms against 2.2, warm). Logical units alone support either conclusion. **All budgeted results
are exploratory** until something other than the system under test enforces the budget.

## Physical cost of full solves

| System | Cold CPU ms | Above the floor ms | Warm CPU ms | Own peak RSS MiB |
|---|---:|---:|---:|---:|
| floor: start, read, validate | 32 | 0 | | 15.1 |
| **competitor** | **42** | **9** | 2.2 to 2.4 | 15.7 |
| Group B, graph with conflict bound | 56 | 24 | 9.2 | 15.6 |
| official `symbolic` | 60.5 | 29 | 17.5 | 15.7 |
| official `table` | 78 | 45 | 14.0 | 15.8 |
| official `rhizome` | 123.5 | 91.5 | 12.4 | 15.6 |
| Group A Prefix | 147 | 114 | **0.54**, index kept | 24.6 |
| Group A Frontier | 152 | 119 | 4.8, index kept | 24.6 |

- **A cheap fix halves the cost of the official graph systems.** With two caches added, `rhizome`
  drops from 123.5 to 59 ms and `table` from 78 to 60. `symbolic` gains nothing. Most of the
  distance between the official systems is a missing cache, not a mechanism.
- **Group A's index is the better structure once it exists.** It keeps one bit per distinct function
  and prefix sums over the outputs. Compiling it takes about 90 ms. After roughly 48 worlds in one
  process it has paid for itself against ours. It cannot take a record back, which ours can.
- So there is no single cheapest design: ours for one-off or changing evidence, Group A's index for
  a long-running process with fixed evidence. Both are conventional, and neither needs a ledger, a
  conflict bound or a weighted graph.

The correction behind H3 matters for how far to trust this report. The frozen run said our full solve
cost 2% of Frontier's quarter solve. That was an artefact: Group A's code compiles its index again in
every call, and we had promised it every cache it could use. `DEVIATIONS.md` has the details.

## Revision

| CPU ms per world, 10% withdrawals | Apply events | With a full report after each event | One audit at the end | KiB held |
|---|---:|---:|---:|---:|
| recompute | 112 | 204 | 80 | 137 |
| live | 19.3 | 109 | 80 | 137 |
| view | 26.8 | 118 | 15.6 | 3,071 |
| ledger | 12.1 | **103** | 11.2 | 1,858 |
| **competitor** | **1.5** | 125 | **0.2** | 297 |

The ledger wins the report column. A report there lists every admissible rule with its misses, which
can be thousands of rules early in a stream. The ledger has the lists at hand, while counts have to
derive them. Genesis answers need at most two witness rules per law, so that column is not the cost
of a Genesis answer, but a system that explains everything at every step would pay it. Systems that
store nothing (`recompute`, `live`) hold half our memory.

Inside Group B's own representation the ledger does what it was built for: with withdrawals it needs
12.1 ms where the same search without a history (`live`) needs 19.3. Our gain comes from keeping a
different state. The result is that counts make a ledger unnecessary here, not that the ledger fails
at its job.

As one law grows from 10 to 160 records, the competitor stays 3.1 to 4.6 times cheaper per event,
with no clear trend. `view` grows to 3.1 MiB for one law. The ledger stays flat near 0.3 MiB, so the
fear that reversible reasoning explodes in memory is **not** confirmed for Group B's ledger.

## The assumptions, one by one

**Partial proof and lost knowledge.** Frontier recovers 14 points fewer laws than Prefix, and our own
adaptive arm loses 12. But it proves *more* claims that nobody asked about, so the loss is in general
rules and not in everything outside the query. In these packets the claims not queried are
single-record readings, so this is a narrow test of "useful underlying knowledge".

**Unknown fault bound.** Strict reasoning mostly fails loudly. With three faults under a bound of two,
no rule fits in 97% of laws. In the 11 laws where one does, 10 of 118 definite labels are wrong. The
opposite error is quieter: a bound that is too generous never lies, but at two faults above the truth
10 to 24% of labels are left open. Reading the bound off the data (the smallest that lets a
rule fit) gives 0.1 to 1.7% wrong labels, and adding one to it gives at most 0.05%. The conflict
bound loses force as the assumed bound grows: in Group B's own search it saves 14.5% at a bound of
two and 6.8% at four.

**Correlated evidence.** One wrong source recorded three times always excludes the true rule. With
about 13 other records, 96.5% of laws raise the alarm. **With only five other records, 32% of laws
get a wrong definite label, and 61% of the definite labels given are wrong.** Withdrawing the one copy
that was caught does not help when there were four: 29% of laws stay wrong. Counting misses per
source removed every wrong label. That repair was told which records share a source. Finding that out
is the hard part, and we did not test it.

**Withdrawal and surviving conclusions.** Verdicts proved from half the records were cached, then one
used record was withdrawn. 1.9% of cached verdicts became unsupported, and 11% of withdrawals left at
least one behind. Withdrawing a record *known* to be false while keeping the bound at two reopens 59%
of settled laws. Lowering the bound by one at the same time reopened none of 106. A ledger that
remembers reasons does not repair either by itself. The first needs a recheck of every certificate,
the second a rule for the bound.

**Abstention.** Strict semantics leaves 5% of records open in our cases and 6.6% in official worlds,
but 60% of official laws. A posterior answers every open record with 2.5% wrong in our cases and 6.3%
in official worlds. At a threshold of 0.9 it answers 80% of them in official worlds with 2.0% wrong.
Its prior was written by us for our own cases, so the official column is the fairer one. Whether 2%
wrong is acceptable is a question of cost, not of reasoning.

**Graph.** For the same output, weighted search costs about twice as much as shared reachability. On
worlds of the official size (about 97 claims) this is a fraction of a millisecond, so replacing the
graph is a simplification and not a speed-up that matters here. Edge weights changed no answer. The
official `symbolic` system already traces without a weighted graph, so the replacement exists.

**Our own design.** Its cost grows with the rule space: 32 times the CPU at 64 times the rules. A
space that cannot be listed rules it out. `consensus`, which does not list rules, stayed
1.5 to 2.0 times slower and did not overtake, so our fallback for large spaces is unproven.

Six counterexamples small enough to check by hand are in `tests/test_counterexamples.py`, judged by
the official oracle. With a bound of two and readings at a single input:

| Readings | Verdict | Shows |
|---|---|---|
| 5, 5, 5, 9 | 9 is contradictory. Withdraw one 5 and everything is open | A proof voided by removing a *true* record |
| 5, 9, 9, 9 (truth 5) | 5 is "contradictory", no alarm | One fault above the bound, in agreement |
| 5, 5, 9, 9, 9 (the 9s are one source) | Both 5s are "contradictory" | Copies overrule two independent sources |
| 5, 5, 9 | All open | Abstention at two to one |
| 5, 7, 9, 11 | No rule fits | Faults that disagree do raise the alarm |

## Prior art

Every mechanism has a published counterpart (`PRIOR-ART.md`): k-version spaces for the task, truth
maintenance and counting view maintenance for the ledger, interval-sensor fusion for the conflict
bound, adaptive query processing and stochastic function evaluation for the scheduling, selective
classification for abstention. Conflicts, revisable assumptions and information-driven measurement
were already combined in model-based diagnosis in the 1980s. We found no direct treatment of three
things, in a search that was targeted and not exhaustive, and we claim no novelty for them: the value of
adaptivity when evidence is shared between many dependent queries, partial proofs that stay valid
under withdrawal below the cost of rechecking, and certain answers under an unknown bound with
copied sources.

## Recommendation

1. **Pause work on the integration.** There is no evidence that it helps and no system to test.
   Before more is built, run a complete ablation against the best conventional design, with the
   margins in `REJECTION-CRITERIA.md`.
2. **Replace the ledger with counts** wherever the state is a count. Keep a ledger only for a task
   where undoing needs reasons, or where full listings dominate the work.
3. **Drop the conflict bound** from any system that checks a record against all rules at once.
4. **Keep adaptive partial proof as a scheduler**, and only where a record costs more than the
   scheduling it takes to avoid it (about a millisecond for ours). Say which laws it gives up.
5. **Fix correctness before speed.** Recheck cached proofs on every withdrawal, lower the bound when
   a known fault leaves, and count faults by source. No historical system we read does all three,
   and neither does the competitor.
6. **Use two conventional baselines from now on**: this competitor for cold or changing evidence,
   and Group A's own index, kept warm and without any adaptivity, for fixed evidence. A merger of
   the two (that index with counts) is the obvious next design. We have not built or tested it.
7. **Hold the next trial elsewhere.** Genesis has free records, a small listable rule space and a
   state that is a count, and all three favour us. Section D of `REJECTION-CRITERIA.md` describes a
   task where Rhizome could win.

If the next study also stays within a task like this one, we expect conventional methods to keep
explaining the gains. On a task with costly records *and* withdrawals that hit cached proofs, we do
not know.

## Limits of this report

- **Independent in design, not in knowledge.** We read both historical studies, and the bitmap idea
  is in the official generator and in Group A's work. The scheduler solves the same problem as
  Frontier and was written by people who knew it.
- **One task family, one machine, Python only.** In a compiled language constants would change, above
  all for anything that leans on big-integer arithmetic.
- **Calibration came first.** Calibration seeds 3001 to 3010 showed the likely outcome of most
  hypotheses before the freeze. The readings in `READINGS.md` were written after that.
- **Cold timings have a resolution of 1 ms** and include compiling source files at start, which weighs
  on small systems. We did not separate that part.
- **A known defect in our scheduler.** It sometimes believes that a query needs nothing more when it
  does. When reading until settled, 4 of 6,300 queries were left open. None was answered wrongly. We
  left it in, because the evaluated code is frozen.
- **References were checked against titles and abstracts**, not full texts.
- **Our limitation cases are our own.** Fault rate, fault size and prior were chosen by us.
- No sealed world was generated, no language model was evaluated, and no file outside
  `research/phase_one/challenger/` was changed.
