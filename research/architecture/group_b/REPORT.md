# Research Group B: what Rhizome's core should do

**Status:** synthetic study on public development worlds. It measures the work needed to reach exact answers on a small, closed task. It is not evidence that Rhizome reasons better than anything else, or that people reframe questions with it.

- [PREREGISTRATION.md](PREREGISTRATION.md): hypotheses, thresholds and selection gates, committed in `804787b` before any candidate existed
- `2261cd40a37474d172c1d2e3ab405ee889225165`: the commit that froze candidates, runner and analysis; the 40 evaluation seeds are derived from its hash
- [results/tables.md](results/tables.md): every cell of every study

## 1. Answer

Rhizome's principles do have computational content, but not where the prototype puts it.

| Principle | Recommendation | Basis |
|---|---|---|
| Conflict as data | **Use a clash as a constraint, not as friction.** Two sources that cannot both be right prove that one is false. That fact should limit what the search considers. | Passed all gates |
| Time is texture | **Keep a ledger of why each alternative was excluded.** Withdrawing a source then reopens only what depended on it. | Passed all gates |
| Do not flatten | **Keep all supported alternatives, but show the leading one, labelled as open.** Strict plurality said nothing in 85 percent of cases, and the best guess was right in 69 percent of those. | Descriptive, no gate |
| Friction weights | **Remove them from the search.** Sorting a plain table by number of clashes found more contradictions than Rhizome did. | A1 held |
| Graph or table as the search core | **Undecided.** The table wins by the harness's work units, the graph wins by CPU time. | Exploratory, section 4 |

Neither recommended mechanism is new. The constraint is ordinary bound tightening. The ledger is a lazy form of incremental view maintenance, close to a truth maintenance system. The finding is that these are the forms in which Rhizome's principles pay off here, and that the prototype has neither.

## 2. Conflict in a static world

40 worlds, 320 laws. All 36 cells and all six published systems were exact at full allowance.

**Friction is only scheduling.** Conflict F1, pooled:

| Inference allowance | Rhizome as published | Plain table, clashing laws first |
|---|---|---|
| 5% | 0.946 | 1.000 |
| 2% | 0.609 | 0.946 |
| 1% | 0.365 | 0.727 |

This settles the open point R14 in the harness's design notes. Much of the gap comes from the table core, which is cheaper in these units. The narrow conclusion is that Rhizome's conflict signal needs no weighted graph.

**As a constraint, conflict saves work in every core.** Ratios below 1 favour the constraint. Intervals are 95 percent, from resampling worlds.

| Core | Units, against no use of conflict | Units, against the same row order without the constraint | CPU, against no use of conflict |
|---|---|---|---|
| table | 0.885 | 0.882 | 0.894 (0.840 to 0.943) |
| early-stopping table | 0.859 (0.841 to 0.878) | 0.842 (0.823 to 0.862) | 0.892 (0.831 to 0.957) |
| graph | 0.761 (0.726 to 0.795) | 0.755 (0.723 to 0.787) | 0.770 (0.726 to 0.813) |

Only 153 of the 320 laws contain a provable falsehood, so all of the saving comes from about half of them.

**The registered gate:** the best design with the constraint used 0.855 (0.837 to 0.874) of the units and 0.907 of the CPU time of the strongest rival without it. The margin is real but modest. Without the smarter row order described in section 6, the constraint comes to 0.909 of that rival and would miss the 10 percent bar.

## 3. Revision over time

At 10 percent retraction, over 4,197 events:

| System | Units, stream | Units, stream and audit | CPU, stream, audit and reports | CPU without reports | Most cells kept for one law |
|---|---|---|---|---|---|
| recompute | 4,998,366 | 8,095,536 | 15.8 s | 10.6 s | 0 |
| live (forgets why) | 873,239 | 3,970,409 | 10.1 s | 5.4 s | 2,040 |
| view (standard) | 1,207,080 | 1,207,080 | 7.3 s | 2.4 s | 6,156 |
| **ledger** | **509,256** | **592,921** | **6.2 s** | **1.3 s** | 2,903 |

- All four agreed with the oracle on all 12,861 events and every audit, across the three retraction rates.
- The ledger cannot use more units than `view`, by construction. What was open is the size of the saving and whether it survives in real time. It does: 0.851 of the CPU of `view` (0.828 to 0.881), the closest rival.
- **Remembering why pays more as evidence becomes less stable.** The ledger uses the same units as `live` without retractions, 58 percent at a 10 percent rate and 38 percent at 30 percent.
- **It pays most for auditing.** Asking of every record "would the conclusion change without this?" added 16 percent to the ledger's units. It more than quadrupled those of `live`.
- **Resurrection becomes something the system can compute.** 185 of 305 retractions (61 percent) brought back at least one excluded rule. 19 of them reopened a settled law. In the prototype, `RESURRECTS` is an edge someone types in.

## 4. Do not choose a core from these work units

This was found after the results were in, so it is exploratory.

By units, the graph core costs about three times as much as the early-stopping table. By CPU time it is the fastest. The best design by CPU is the graph with the constraint, at 0.770 (0.726 to 0.813) of the best rival by CPU. The design chosen by units only ties with that rival, at 1.003 (0.932 to 1.075).

The published timings show the opposite order for an incidental reason. Both published systems rebuild the list of partial rules for every search, and the graph does so three times as often.

| CPU over 10 worlds | table | graph |
|---|---|---|
| as published | 525 ms | 1,114 ms |
| same algorithm, list cached | 223 ms | 179 ms |

This confirms risk R2 in the design notes with a concrete case: **the harness's ranking of table over graph depends on the unit chosen.** The verdict on the constraint does not, because it holds within every core on both measures. My registered CPU gate compared only against the rival chosen by units, so it would not have caught this.

## 5. The price of flattening

At 10 percent retraction, over 3,199 events with at least four live records:

| | Committed | Wrong when committed |
|---|---|---|
| Keep only the best fit | 100% | 26.3% |
| Commit only when all supported rules agree | 15.1% | 0% (guaranteed by the true fault bound) |

When strict plurality stayed silent, the best fit was right 69 percent of the time. A system that only says "this is contested" is never wrong here, but it withholds useful information. The first layer of the interface should show the leading alternative, what else is still supported, and which sources the difference rests on. The ledger's audit supplies the last part.

These shares depend on how the worlds were built. The generator deliberately mixes open and settled laws, and streams include early stages with few records. Only the trade-off should carry over, not the numbers.

## 6. Hypotheses and gates

| # | Prediction | Prior | Result |
|---|---|---|---|
| A1 | A clash-sorted table at least matches Rhizome's conflict F1 | 95% | held |
| A2 | Cheapest-first recovers more laws than clash-first at 5, 2 and 1 percent | 80% | **failed**: tied at 5 and 2 percent, ahead only at 1 percent (0.575 against 0.522) |
| A3 | Clash-first finds more contradictions at 2 percent | 65% | **failed**: tied at 0.991; ahead at 1 percent (0.832 against 0.751), which was not the registered test |
| A4 | Early stopping saves 20 percent on the published table | 75% | held, 0.762 |
| A5 | The constraint saves 10 percent on the graph core | 60% | held, 0.755 and 0.761 |
| A6 | It saves 10 percent on the early-stopping core | 25% | held, 0.842 and 0.859; I expected it to fail |
| B1 | `view` needs at most half the units of `recompute` | 85% | held, 0.242 |
| B2 | `ledger` needs at most half the units of `view` | 70% | held, 0.422 |
| B3 | `ledger` needs at most 80 percent of the units of `live` | 75% | held, 0.583 |
| B4 | `ledger` uses less CPU than all three others | 55% | held, 0.394, 0.612 and 0.851 |
| C1 | Flattening is wrong in at least 25 percent of events | 70% | held, narrowly: 26.3 percent |
| C2 | Plurality is silent in at least half of events | 70% | held, 84.9 percent |

A2 and A3 failed because my allowances were too generous for the stronger core, which had nearly finished at 2 percent. That is the ceiling effect the harness already warns about.

### Deviations from the preregistration

1. **One rival added before the freeze.** While debugging I saw that checking distinct inputs before replicates is a conventional improvement I had left out. It joined the pool of rivals as the `+spread` cells and became the strongest one, which made the gate harder. The constraint was also combined with it, and that combination is the design that passed.
2. **An ambiguity settled before the freeze.** The gates did not say whether the ledger is judged with or without the audit. The code requires both.
3. **Debugging results were seen first.** Dev seeds 2001 to 2010 already showed the same pattern. No hypothesis or threshold changed in response.
4. **Section 4 is not preregistered.**

Two faults were found and fixed before the freeze, both in the audit of study B. One left a record out of the ledger after an early stop, and an oracle test caught it. The other denied `recompute` and `live` the early stop that the ledger had, which would have flattered the ledger.

## 7. Proposed architecture

```
sources ──> event log ──> ledger ──────────────> conclusions
            assert,       alternatives, and      settled / open / contested,
            retract       the evidence that      leading alternative,
                          excluded each          sources it rests on
                              ^
            contested sites ──┘ limit how much more may be wrong
```

What this would mean for the prototype. This section is a design inference, not something I tested:

- **Event log.** Nodes and edges have a start year but no way to be withdrawn, so a snapshot can show when an idea appeared but not when its support was removed. Record assertions and retractions, and derive snapshots from them.
- **Justifications.** Give every rejected or superseded idea a link to the evidence that ruled it out. `RESURRECTS` can then be proposed by the system when that evidence falls, and confirmed by a person.
- **`CONTESTS` as logic.** Record that both sides cannot be right, and use it in inference. Keep `tension` for display only.
- **Audit view.** "Which sources does this rest on?" is cheap with a ledger, and closer to the README's goal than a path cost.

### What must be settled first

1. **The fault bound.** The constraint works only because the task states that at most two records per law are false. Real sources come with no such number. Without a defensible one, a clash proves that something is wrong but limits nothing. The ledger's kernel here uses the same bound to exclude rules. Its bookkeeping does not depend on that particular rule, but this was not tested.
2. **What an alternative is.** Here it is one of a few thousand published rules. For interpretations of quantum mechanics, nobody has listed them.
3. **The search core**, using a cost measured from outside instead of self-reported units.

## 8. Limits

- One author wrote the candidates, the baselines and the comparison. The added baselines may still not be the strongest possible.
- One world profile, the harness's `baseline`. Savings from the constraint should shrink with fewer clashes and grow with more, but I did not measure that.
- The constraint and the ledger were tested separately. Nothing here shows that their savings add up.
- Retractions are random. Real ones target suspect sources, and could behave differently.
- The revision study updates laws only, not the layered claims that rest on them.
- CPU times are for one machine and CPython 3.13. Both cores are plain Python, and a compiled or vectorised version could rank differently.
- Candidates ran in one process, not in the harness's sandbox. A test checks that they import nothing private.

## 9. Reproduce

Standard library only, Python 3.11 or newer. Developed and run on 3.13. From this directory:

```bash
python3 -m unittest discover -s tests -t .
python3 -m lab.calibrate
python3 -m lab.study --commit 2261cd40a37474d172c1d2e3ab405ee889225165 --out DIR
python3 -m lab.analyze DIR
```

- The first command runs 30 tests. One is a positive control: it overstates the constraint by one fault and checks that the exactness gate notices.
- The second reproduces all 168 published totals for the six systems on dev seeds 1 to 10.
- The third takes about 10 minutes on four cores. A second run gave byte-identical `a.json` and `b.json`. Timings in `cpu.json` vary.
- `python3 -m lab.explore results` repeats section 4.

The Genesis harness was not modified. No private world was generated. No other research branch was inspected.
