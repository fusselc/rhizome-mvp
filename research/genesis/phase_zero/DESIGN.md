# Design, assumptions and leakage risks

Written for whoever red-teams this harness. File references are relative to this directory. This version describes the harness after the audits of `01173ca` and `46864a7`. What changed and why is in [REMEDIATION.md](REMEDIATION.md).

## 1. What a world contains

- **Laws.** Eight per world. Each is one hidden rule from six published finite integer families (`genesis/contract/families.py`): affine, quadratic, modular, threshold, two-input affine, gated.
- **Records.** 8 to 18 per law, on 3 to 10 distinct inputs, shuffled together. Each has inputs, a value and a stated tolerance of 0 or 1.
- **Claims.** Readings of half the records, then three layers (24, 12, 6) that combine earlier claims with sum, difference, max or min. The 42 non-reading claims are all queried. `mentions` links are decoys that carry no evidence.

The share of underdetermined laws (20 to 80 percent) and the chance of faults (20 to 60 percent for each of two possible faults) are drawn per world, so no fixed count can be exploited.

### How a law is made

1. Draw a rule family and a number of faults.
2. Draw a design: which inputs are observed, how often, with which tolerance, and which records are faulty.
3. Try 40 random combinations of rule, noise and fault sizes on that design. Keep the design only if at least 10 leave the law underdetermined and at least 10 leave it determined. Otherwise adjust it or start again.
4. Use the first combination with the status that a separate coin asked for.

The coin has no influence on steps 1 to 3. For a given seed, everything public about a law except its values is therefore the same whichever way the coin falls, and `tests/test_generator.py` checks this. Counting records or inputs cannot reveal the status.

The cost is that worlds are not a natural sample. They hold only designs where both outcomes are reasonably likely.

## 2. Keeping three kinds of trouble apart

| Kind | Definition | How it is guaranteed |
|---|---|---|
| Noise | gap from the true value is at most the stated tolerance | drawn from that range |
| Injected contradiction | gap of 4 to 11, always beyond tolerance | at most 2 per law, a published bound |
| Underdetermined law | two or more inequivalent rules fit the evidence | confirmed by the exhaustive oracle before the law is accepted |

A rule is **admissible** if at most two records of its law disagree with it. Every reference label follows from the set of admissible rules:

- Law: determined if all admissible rules agree on the whole domain, otherwise underdetermined.
- Record: contradictory if every admissible rule disagrees with it, consistent if none does, otherwise undetermined.
- Claim: tainted if every joint choice of admissible rules makes a source record false, sound if none does, otherwise indeterminate.

The reference is therefore what the evidence supports, not the hidden rule. An injected fault that nobody could identify is labelled undetermined, and calling it a contradiction is not rewarded.

## 3. Accepting and scoring a run

The evaluator refuses a run (exit code 2) unless all of this holds:

- The manifest names exactly the seven registered systems, each with every required field and consistent values.
- Every system was given this packet, and the answer files match the recorded hashes. No file is missing or extra.
- The staged code and the limits are the ones in this checkout.
- The truth file is complete and well formed, and every published value equals its hidden rule plus its hidden offset. Noise and faults must be within their bounds, and the recomputed oracle must agree.
- The settings recorded in the truth file could have produced the packet (see Settings).
- Rebuilding the world from the recorded seed and settings gives the same packet and the same truth file, byte for byte (see Rebuilding).
- If `--truth-sha256` is given, the truth file has exactly that hash.
- In confirmatory mode, the conditions under Modes hold.

Every refusal is printed as `integrity check failed: ...` and leaves no report. This includes failures the code did not foresee: they are reported as `unexpected`, with the type of the error, and are refusals all the same. A traceback can therefore never be mistaken for a scored run. A report that cannot be written completely is removed.

### Settings

`genesis/private/truth.py` compares the settings recorded in the truth file with what the two files contain.

| Setting | What must hold |
|---|---|
| number of laws | exactly eight |
| `records` | every law has a number of records within the bounds |
| `inputs` | every law has a number of distinct inputs within the bounds; a law with fewer records than the lower bound needs as many distinct inputs as it has records |
| `noisy_percent` | tolerances are 0 or 1; all are 0 if the chance is 0, and all are 1 if it is 100 |
| `fault_percent` | no faults if the upper bound is 0; two faults in every law if the lower bound is 100 |
| `open_percent` | no underdetermined law if the upper bound is 0; no determined law if the lower bound is 100 |
| `layers` | the number of derived claims at each depth equals the setting |
| `fan_in` | every derived claim has a number of parents within the bounds |
| readings and queries | half of the records are read, once each, and every derived claim is queried |
| `families`, allowances | the packet's families and limits follow from the settings |

A chance strictly between 0 and 100 percent is checked for its range only. Observed shares are never compared with it. Any mix of outcomes is possible under such a chance, so a comparison would refuse honest worlds.

Malformed settings are refused, not crashed on. That includes values of the wrong type anywhere, such as a list or an object where a family name belongs.

### Rebuilding

The generator is a pure function of seed and settings. `genesis/evaluator/regenerate.py` runs it again and compares both files byte for byte. This catches what the checks above cannot: settings that fit the packet but were not the ones used, another seed or canary, and a different hidden rule that fits the evidence equally well.

What it cannot do:

- **Tell apart two settings that give the very same world.** At dev seed 1, raising the upper fault chance from 60 to 61 changes nothing except the number recorded. Only a hash stored elsewhere shows which file is the original. A test demonstrates this.
- **Show when the seed was chosen.** A world that follows from its seed may still have been picked after looking at results.
- **Run for free.** It costs one more generation, a few seconds for the published profiles. The search for each law stops where the truth file says the original search stopped, and that number may not exceed 200,000, which is the generator's own limit. A hostile file can still keep the evaluator busy for a long time before it is refused.

### Modes

`--mode development` is the default. `--mode confirmatory` is refused unless all of this holds:

- `--truth-sha256` is given, and the truth file has that hash.
- `--commitment-ref` says where the hash was kept: 1 to 200 printable characters, recorded as given.
- The seed is not a public development seed, because anyone can rebuild the truth of those.

`scores.json` states the mode, whether a hash was checked, the note, and that the world was rebuilt. The one-step `genesis.benchmark` offers no confirmatory mode.

**The program cannot check who held the hash, or when it was stored.** A reader has to establish that from the place the note names. Nothing here makes a run confirmatory except the process around it. No confirmatory run has been made.

### Scores

- **Rule recovery.** Rules are compared by their values over the whole domain, so equivalent forms score equally. An open law needs two admissible rules that really differ. A confident guess on an open law is an overclaim even if it matches the hidden rule.
- **Conflict detection.** Precision, recall and F1 on records labelled contradictory, plus how often noise is mistaken for contradiction.
- **Traceability.** The exact source set, with a valid step-by-step chain to each record. Any valid chain earns full marks.
- **Uncertainty.** `unresolved` is always allowed. It earns nothing and is reported separately from wrong answers.
- **Execution.** `answered`, `abstained` or `invalid`. Malformed, crashed, leaking or over-budget output is `invalid`. It earns the same as silence but is never reported as abstention.
- **Chain diagnostic.** How often a chain avoids intermediate claims that rest on some other false record. It is not part of any score, and the task statement does not mention it.
- Metrics with nothing to measure are null, not 0 or 1. There is no composite score, because weighting one would be a research decision.

## 4. The seven systems

All seven receive byte-identical packets and share the answer format, the final assembly step and the budgets.

| System | Rule search | Source tracing |
|---|---|---|
| table | vote counting over the last parameter, grouped by the others; laws in id order | iterated joins |
| table_conflict | as table; laws with the most clashing rows first | as table |
| symbolic | interval propagation and splitting | sources derived once per claim and reused |
| graph | expansion from anchor records, in id order | shortest path |
| graph_degree | as graph, ordered by weighted replicate edges | cheapest path |
| rhizome | as graph_degree | as graph_degree |
| rhizome_shuffled | as graph_degree | as graph_degree |

### What each comparison isolates

The last four run the same code (`graph_core.py`) and differ only in the weights on replicate edges. A replicate edge joins two records of one law at the same inputs.

| Comparison | The only difference |
|---|---|
| graph_degree against graph | Edges have a weight, the same for all. A record's tension depends only on how many replicates it has. |
| rhizome against graph_degree | Edges have types. An edge between records that cannot both be right weighs 90 instead of 10. |
| rhizome against rhizome_shuffled | Same edges and same set of weights. The shuffled form deals the weights out to edges by a fixed permutation. |
| rhizome against graph | All of the above together. This one cannot say which part matters. |
| table_conflict against table | The order in which laws are searched, and the traversal units paid to find that order. Rule search and tracing are the same functions. |
| any graph system against table, table_conflict or symbolic | A different algorithm. This does not isolate a mechanism. |

Weights affect three things: the order in which laws are searched, which records are used to propose and test rules, and which path is chosen to a source.

The weights are the prototype's `EDGE_TENSION_DEFAULTS` from `backend/app/models.py`, unchanged and not tuned.

### The conflict-prioritised table

`table_conflict` was added after the second audit. It is the conventional control for R14: it gives a plain table the one signal that the weighted graphs use and the table does not. It imports the table's rule search and tracer unchanged (`genesis/investigators/table_conflict.py`). The six earlier investigators were not modified.

A **clash** is a pair of rows of one law at the same inputs whose values differ by more than the sum of their tolerances. This is the test by which `rhizome` calls an edge contested. It uses the public packet only.

What differs from `table`:

| | table | table_conflict |
|---|---|---|
| Order of laws | by id | by number of clashes, most first; ties by id |
| Extra traversal work | none | one unit per pair of rows compared, as the task statement requires of every system |
| Order of spending traversal | tracing | tracing first, exactly as the table does it, then comparing pairs with what is left |
| When the allowance runs out | tracing stops | pairs that are no longer covered are not compared and count as no clash |
| Rule search within a law | `table._search` | the same function |
| Tracing | `table._tracer` | the same function |

It therefore never traces less than the table. With the full allowance on dev seeds 1 to 3, its answer equals the table's in everything except the work it reports, which includes the extra traversal. A test asserts this.

What differs from `rhizome`:

| | table_conflict | rhizome |
|---|---|---|
| Signal | number of clashing pairs per law | sum of edge weights per law: 90 for a pair that cannot both be right, 10 for a pair that can |
| Order of laws | most clashes first | highest total tension first, so a law with many agreeing replicates can outrank a law with one clash |
| Records within a law | the table's order | the calmest records anchor a rule, and the most tense test it first |
| Rule search | vote counting | expansion from anchor records |
| Tracing | iterated joins | cheapest path, where a claim costs 20 plus the tension of the most tense record beneath it |
| Order of spending traversal | tracing, then comparing pairs | weighing pairs, then weighing claims, then tracing |
| Packet and limits | identical | identical |

These two differ in many things at once. A difference between them says which implementation did better on these worlds, not which mechanism caused it.

### Path weights

At `01173ca`, tension was attached to records only. Two equal-length paths to one source end at the same record, so they always cost the same and ids decided. The chosen paths were those of plain hop count, so `graph` also serves as the version of Rhizome without this change.

A claim now has the tension of the most tense record beneath it, and stepping onto it costs 20 plus that tension. The maximum is used because a sum would count shared evidence more than once. The weights come only from public values and links.

This is one reasonable rule, not the only one. It can prefer a longer path over a contested one.

"Rhizome" here means this edge-weighting mechanism applied to this task. It does not run the backend application. A reviewer should judge whether it represents Rhizome fairly before any comparison is taken seriously.

### Budgets

| Cost | Unit | Who enforces it |
|---|---|---|
| CPU time | 60 s | kernel |
| Wall time | 120 s | runner |
| Memory | 512 MiB | kernel |
| Output | 4 MiB, plus 64 KiB of stderr | runner |
| Inference work | one check of a record against a rule, partial rule or box of rules | **the system itself** |
| Traversal work | one evidence link followed, one known source carried across a link, or one pair of records weighed | **the system itself** |

The two work allowances are separate and stated in the packet. At 100 percent, inference covers every rule against every record. Traversal covers every link once per query and once more to prepare, plus every pair of records within a law. The same formula applies to every system.

The evaluator voids an answer that reports more than its allowance. It cannot detect a program that reports too little, and a test demonstrates this: an answer that did all the work and reports none is accepted with full marks. Tests check that the seven systems here charge for each record check and each link read. [WORK-ACCOUNTING-PROPOSAL.md](WORK-ACCOUNTING-PROPOSAL.md) compares three ways of measuring work from outside. None of them is implemented. Building an index of the packet and writing out a finished chain are free for all.

CPU, wall time and memory are recorded in `runtime.json`, apart from the work counters in `scores.json`.

## 5. Isolation

Each investigator runs in its own sandbox (`genesis/runner/launcher.py`):

- new user, mount, network, PID, IPC and UTS namespaces
- a fresh read-only root holding only the Python runtime, `contract/` and `investigators/`; the host filesystem is detached, and `/proc`, `/dev`, `/home` and `/tmp` are absent unless the Python runtime itself lives under one of them
- all capabilities dropped, `no_new_privs` set, and a system-call filter that refuses sockets, new processes, mounts, namespaces and tracing
- a fixed environment, no inherited file descriptors, and the packet on stdin as the only input besides the system's name

If any step fails, the investigator does not start. The sandbox attacks also run outside the sandbox as positive controls, so an attack that is simply broken cannot pass as a defence. `tests/mutants.py` removes layers one at a time and also checks that the file and network barriers hold without the system-call filter.

## 6. Difficulty profiles

`genesis/private/config.py` defines a baseline and 21 profiles. Each changes one thing: rule families, observation counts, noise, faults, ambiguity, chain depth and branching, or an allowance. They were fixed before any system ran on them.

Some values were adjusted first, looking only at whether the generator could produce such worlds. Sparser or noisier settings failed for some rule families, mainly threshold laws. The balance rule in step 3 of section 1 was relaxed from 12 to 10 of 40 draws for the same reason.

- `rules-few` makes the hypothesis space smaller. No profile makes it larger than the original.
- The allowance and chain profiles reuse the baseline's laws and records at the same seed. They are not independent samples.
- `chains-wide` has no `difference` claims, because those take exactly two parents.

No profile is recommended here. Choosing one by which system it favours would defeat the purpose.

### Records

`genesis.characterize` runs every profile on dev seeds 1 to 10 and keeps the individual results, not only totals.

| File | Content | Reproducible |
|---|---|---|
| `records.jsonl` | one line per world: profile, seed, the evaluator's `scores.json` unchanged, and for every system the outcome, exit code and hashes of answer, stderr and input, with the limits and the hash of the staged code | byte for byte |
| `measurements.jsonl` | wall time, CPU time and peak memory of every run, with Python version and platform | no |
| `results.json` | totals per profile, computed from `records.jsonl` and nothing else; it names the hash of the records | byte for byte |
| `tables.md` | the same totals as tables | byte for byte |

Each record carries the mode, the packet and truth hashes, whether the commitment and the rebuild matched, the settings with their hash and profile name, the allowances, and every system's scores, verdicts, execution status and reported work.

`--rebuild RECORDS --out DIR` computes the totals again from the records alone. `--verify DIR` refuses a folder whose totals do not follow from its records byte for byte, whose records are not canonical or repeat a world, or whose measurements describe other runs.

This shows that the totals follow from the records. It does not show that the records are true. For development seeds, anyone can run the characterization again and compare the records byte for byte.

## 7. Assumptions

- **A1.** The rule families, their bounds and the two-fault limit are public. The task is inference in a known finite space, not open-ended discovery.
- **A2.** Laws have independent rules. Their statuses are correlated within a world, because the share of open laws is drawn per world (R6).
- **A3.** Tolerances are stated and true.
- **A4.** Claim values are always computed correctly. Contradictions exist only in records.
- **A5.** The host kernel, the Python runtime and whoever runs the generator and the runner are trusted.
- **A6.** Investigators are the seven fixed programs in this repository. The sandbox is meant to stop mistakes and ordinary cheating, not an attacker with a kernel exploit.

## 8. Leakage and validity risks

### Threats to any future conclusion

- **R1. Ceiling effect, still present.** With enough allowance all seven systems are exact solvers of a finite problem, so they tie. Harder worlds change how much work they need, not what they answer. Only tight allowances separate them.
- **R2. The binding budget is self-reported.** The external limits never came close to binding on the public seeds. The allowances that do separate systems are counted by the systems themselves, and units do not cost the same real time in each. Do not rank systems by work units. The probe behind [WORK-ACCOUNTING-PROPOSAL.md](WORK-ACCOUNTING-PROPOSAL.md) shows both points on development seeds.
- **R3. Shared code.** All systems share answer assembly, and all but symbolic share `solve_last`. The oracle and the generator's fast check share `families.py`, which is checked against hand-computed values.
- **R4. One author.** The generator, systems, oracle, scorer, controls and these fixes were written together. Independent review is still needed.
- **R5. Few positives.** Worlds hold about six certain contradictions, so conflict F1 on one world moves in large steps.
- **R14. The clash signal in a conventional baseline: tested once, and it matters.** Rhizome searches laws with clashing replicates first. `table_conflict` gives a plain table that ordering. On dev seeds 1 to 10 it changed the table's results only under the two tightest inference allowances. There it found more contradictions (pooled conflict F1 0.975 against 0.881 at 2 percent, 0.688 against 0.494 at 1 percent) and recovered about as many rules (67 against 65 of 80, and 31 against 34). The plain table was already ahead of `rhizome` under those allowances, and the ordering widened the gap: pooled over the ten seeds, no score of `table_conflict` was below `rhizome`'s in any profile. The unscored chain diagnostic is the exception, and it resembles Rhizome's own objective (R15). This is one implementation. A symbolic solver with the same ordering was not written, and a better use of the signal may exist. Development seeds, so software verification only.
- **R15. The chain diagnostic resembles Rhizome's objective.** It rewards avoiding contested evidence, which is what the path weights aim for. A good result there shows that the weights do what they were built to do, not that tracing is more accurate.

### Ways information could leak

- **R6. Residual shortcuts.** Measured by `genesis.controls` on dev seeds 1001 to 1300, with details in the [verification report](PUBLIC-DEV-VERIFICATION.md):
  - Metadata alone did not predict law status better than chance.
  - **Values do, without fitting a rule.** Within affine laws the signal is strong. A likely reason is that large values cannot come from modular or threshold rules, so they rule out alternatives. This is real evidence, but a system could use it without recovering the rule.
  - Law statuses are correlated within a world. A system that has solved some laws could guess the rest better than chance.
  - Some record and claim labels follow simple counts: smaller laws have a higher share of faulty records, and claims with more sources are tainted more often. A fixed limit on faults per law makes this hard to avoid.
  - Clashing replicates point to contradictions. That is intended evidence.
  - Metadata may also hint at the hidden family, since designs are chosen per family.
  - Stronger models than the ones used could find more.
- **R7. Dev seeds are guessable.** Anyone can regenerate a dev world with its answers. That is intended, and it is why dev results show nothing about ability.
- **R8. Same user account.** The runner has no truth argument and never opens the truth file, but it runs as a user who could. For a sealed evaluation, keep the truth on another machine.
- **R9. The system-call filter is a deny list.** A dangerous call missing from it would be allowed, and a future kernel may add one. The namespaces and read-only root are the second barrier.
- **R10. Visible to investigators:** the clock, basic kernel details, the Python standard library, the system libraries, and each other's source. None of these holds world-specific information.
- **R11. Leak detection is literal.** The canary and seed are searched for as plain bytes, so an encoded copy would be missed. The sandbox is the defence; the canary is an alarm.
- **R12. Reports reveal answers.** `scores.json` contains a verdict for every law. Treat reports on private worlds as private.
- **R13. Contamination by reuse.** Nothing in the software stops someone from tuning on a private world after seeing its scores. That needs a process rule.
- **R16. The run manifest is the runner's own statement.** It binds a run to code, packet and limits, which catches mistakes and mix-ups. Whoever controls the runner's machine could forge one.
- **R17. Custody of the commitment is outside the software.** Confirmatory mode checks that a hash and a note were supplied. It cannot check that the hash was stored before the run, or out of reach of whoever holds the truth file.
- **R18. Rebuilding can be made slow.** A hostile truth file can claim up to 200,000 search steps for each law before it is refused. Honest files cost one generation.
- **R19. Records repeat what the evaluator wrote.** `--verify` shows that totals follow from records, not that the records are true.

## 9. Suggested red-team targets

1. Read or infer the truth from inside the sandbox, including through timing or error messages.
2. Find a packet where the oracle and a hand analysis disagree.
3. Find a wrong answer that scores as correct, or a valid one that does not.
4. Predict law status from the packet better than the controls do, without fitting any rule.
5. Show that one baseline is weaker than a competent implementation would be. `table_conflict` is a first answer to R14, not the last.
6. Forge a truth file or manifest that passes without the external hash in a way not described above, or one that makes the evaluator crash instead of refusing.
7. Make one of the seven systems do work that its counters miss.
8. Write records whose totals pass `--verify` but do not follow from them.
