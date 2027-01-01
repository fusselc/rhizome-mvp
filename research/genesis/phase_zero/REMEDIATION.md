# Audit remediation

Response to the independent audit of `01173ca6fb9c9b879ce3c7ae96c87d1a0cf464c4`. Software verification only, on public development seeds and synthetic fixtures.

A second audit followed, of `46864a70d0f878faa1649685ed2e93aa859f5ce1`. Its remediation is the [last section](#second-audit) of this file. The text between here and that section is the first remediation, kept as it was written. Where the second pass changes what it says, [a table](#statements-above-that-no-longer-hold) lists the sentence and what holds now.

| Commit | Content |
|---|---|
| `537b29c58d2a1de96d53b86f165c50a93c1662c3` | regression tests, written and committed before any fix |
| `77137086aa4e1ede05301255d8e2257af570395c` | all fixes, committed before the new version was measured |
| later commits | documentation, measured results and one extra shortcut probe |

All eight findings were reproduced. On `01173ca`, the 22 finding tests failed and the 2 controls passed. On `7713708`, all 24 pass. The test file is unchanged between the two (SHA-256 `0db85ac82c9a0074a3a364bfbc0859525b570867f987b8be68265c2556368854`).

## Matrix

| # | Finding | Reproduced | Status |
|---|---|---|---|
| F1 | Incomplete runs accepted | yes | fixed |
| F2 | Truth file barely validated | yes | fixed; a careful forgery needs the external hash to be caught |
| F3 | Over-budget answers accepted | yes | fixed for reported work; under-reporting cannot be detected |
| F4 | Law status readable from input counts | yes, 48 of 48 | audited shortcut removed; **a weaker one in the values remains** |
| F5 | Graph connectivity and edge weights confounded | yes | fixed |
| F6 | Tracing cost nothing | yes | fixed; self-reported like all work |
| F7 | Equal-length paths indistinguishable to Rhizome | yes | fixed |
| F8 | All systems tie at the ceiling | yes | characterized, **not removed** |

## F1. Incomplete experiment acceptance

- **Reproduced:** yes. A manifest with no systems gave exit code 0. So did missing, extra and inconsistent entries.
- **Cause:** the evaluator looped over whatever the manifest listed and never compared it with a registry.
- **Fix:** `genesis/evaluator/manifest.py` requires exactly the registered systems and every field. It checks each system's packet hash, answer hash, exit code and resource use, and the staged code and limits. Duplicate JSON keys and missing or extra files are refused.
- **Tests:** `F1IncompleteExperiment` (8 tests), `test_scorer.RunManifest`, and 3 deliberate breakages.
- **Result:** every damaged run is refused with exit code 2. An honest run, including one with a crashed system, is accepted.
- **Remaining risk:** the manifest is the runner's own statement. Whoever controls that machine could forge one.

The request asked for "exactly the four registered systems". The number is now six, because Phase 3 adds two controls.

## F2. Incomplete ground-truth validation

- **Reproduced:** yes. With all hidden laws removed and an honest offset set to 9,999, the exit code was 0.
- **Cause:** the evaluator recomputed the public reference but never checked the hidden fields against the packet.
- **Fix:** `genesis/private/truth.py` checks the format, full coverage of laws and records, that each rule is published and allowed, noise and fault bounds, fault counts, and that every public value equals rule plus offset. `--truth-sha256` compares the file with a hash stored elsewhere.
- **Tests:** `F2GroundTruth` (7 tests), `test_scorer.TruthIntegrity`, an end-to-end commitment test, and 3 deliberate breakages.
- **Result:** every damaged file is refused with exit code 2.
- **Remaining risk:** a coherent forgery passes without the hash, and a test demonstrates this. With the hash it is refused. The hash helps only if it is stored where the file's holder cannot change it.

## F3. Unenforced work allowance

- **Reproduced:** yes. A table answer reporting more than the limit was valid and earned full marks.
- **Cause:** the reported number was copied into the scores and never compared with the limit.
- **Fix:** such an answer is now void. `execution.status` separates `answered`, `abstained` and `invalid`, with a reason. The field is named `work_self_reported`.
- **Tests:** `F3WorkAllowance` (2 tests), `test_scorer.BadOutput`, `test_investigators.CountersAreHonest`, and 3 deliberate breakages.
- **Result:** the answer earns nothing, is reported as `invalid (over_budget)`, and the exit code is 1.
- **Remaining risk:** a program that reports too little cannot be detected from outside. The tests cover only the six programs in this repository.

## F4. Experimental shortcuts

- **Reproduced:** yes. Four or fewer distinct inputs meant underdetermined for 48 of 48 laws on dev seeds 1 to 6, and for 1,200 of 1,200 on dev seeds 1151 to 1300.
- **Cause:** open laws were built with 2 to 4 distinct inputs and determined laws with more, and every world had exactly four of each.
- **Fix:** a law's design is chosen without knowing the status it will get, and must allow both. Shares of open laws and faults vary by world. See section 1 of [DESIGN.md](DESIGN.md).
- **Tests:** `F4DistinctInputShortcut` (2 tests), `test_only_values_depend_on_the_status`, `test_shapes_and_category_shares_vary`, and 1 deliberate breakage.
- **Result:** on the same 150 held-out seeds, the auditor's rule is right for 49.4 percent of laws. On dev seeds 1 to 6 it is right for 17 of 48. A model trained on all metadata scores 49.8 percent.
- **Remaining risk:** value statistics predict the status better than chance: 55.3 percent in the planned control, and 57.1 percent with a stronger model added afterwards. Within affine laws that stronger model reaches 74.3 percent. This was found after the design was fixed. The generator was not changed in response.

Other correlations tested: arity, law and record order, tolerance, connectivity, replicate counts, fault frequency and category prevalence. The results are in the [verification report](PUBLIC-DEV-VERIFICATION.md#shortcut-controls), including the unfavourable ones.

## F5. Confounded graph comparison

- **Reproduced:** yes, by reading the code. The ordinary graph had no tension at all, while Rhizome added up edge weights, so the number of edges and their type changed together.
- **Cause:** there was no system between the two.
- **Fix:** `graph_degree` uses the same edges with one weight for all. `rhizome_shuffled` deals Rhizome's own weights out to the wrong edges by a fixed permutation. All four share one implementation. The tension constants are unchanged.
- **Tests:** `F5ConfoundedGraphs`, `test_investigators.MechanismIsolation` (7 tests), and 2 deliberate breakages, one of which changes a constant.
- **Result:** six systems run on identical packets. In worlds without faults, the three weighted systems use exactly the same work, as they should.
- **Remaining risk:** no conventional baseline searches laws with clashing records first. Such a baseline might match Rhizome wherever it does better than `graph` (R14 in the design).

## F6. Free source tracing

- **Reproduced:** yes. With an allowance of zero, all four systems still traced 42 of 42 claims exactly.
- **Cause:** only rule inference was counted.
- **Fix:** inference and traversal have separate allowances and counters. Following a link, carrying a known source across a link and weighing a pair of records each cost one unit. The full allowance is one public formula for every system.
- **Tests:** `F6Tracing.test_no_allowance_means_no_tracing`, `CountersAreHonest`, `Budget`, and 1 deliberate breakage.
- **Result:** zero allowance now gives zero traced claims for all six.
- **Remaining risk:** self-reported, as in F3. One unit does not take the same time in every system.

The first full-allowance formula left no room for weighing claims, so the weighted systems ran out on one tiny hand-made world. It was raised for every system before any measurement.

## F7. Path costs that ignore the path

- **Reproduced:** yes. Rhizome chose `C008→C006→C001→R001`, where C006 also rests on a contested record, over the equally long uncontested route through C007.
- **Cause:** only records had tension, and all paths to one source end at the same record.
- **Fix:** a claim takes the tension of the most tense record beneath it. This uses public values and links only.
- **Tests:** `F6Tracing.test_rhizome_tells_equal_length_paths_apart`, `test_path_weights_come_from_the_evidence_beneath_a_claim`, a hand-worked diagnostic, and 1 deliberate breakage.
- **Result:** Rhizome takes the C007 route. Sources stay exact and chains stay valid.
- **Remaining risk:** the task gives full marks for any valid chain, so this cannot change a score. It costs extra traversal work, which hurts Rhizome when that allowance is tight.

## F8. Ceiling effect

- **Reproduced:** yes. All four original systems scored 1.000 throughout on the public seed.
- **Cause:** the task is finite and the allowance was generous, so each system could solve it exactly.
- **Fix:** 21 predetermined difficulty profiles covering hypothesis space, sparsity, noise, contradictions, ambiguity, chains and allowances (`genesis/private/config.py`), and `genesis.characterize`, which reports every profile, seed and system.
- **Tests:** `test_generator.Difficulty` and `test_reports.Characterization`.
- **Result:** the ceiling remains in 16 of 22 configurations. Only tight allowances separate the systems.
- **Remaining risk:** the only budgets that separate systems are the self-reported ones. Choosing a configuration is a decision for the owner and must not depend on who wins.

## Decisions left to the owner

1. **Difficulty.** Which configuration to use, by a criterion fixed in advance that does not mention any system's rank.
2. **Values as a shortcut.** Accept it as evidence, or rebalance or replace the affine family.
3. **External work accounting.** Whether work must be measured from outside before any confirmatory run, for example by CPU time or a metered interpreter.
4. **Missing baseline.** Whether to add a table or symbolic system that searches laws with clashing records first.
5. **Chain quality.** Whether avoiding contested steps should matter. If so, the task statement must say so to every system.
6. **Representation.** Whether edge weighting on this task represents Rhizome fairly.
7. **Commitment.** Who stores the truth hash, and where.

## Second audit

Response to the second independent audit, of `46864a70d0f878faa1649685ed2e93aa859f5ce1`. According to the owner's request, that audit passed 82 targeted tests and reproduced the six-system offline benchmark byte for byte, and it asked for one more narrow pass with the six items below. Software verification only, on public development seeds and synthetic fixtures.

Not touched in this pass: the Rhizome prototype and its tension constants, the six existing investigators, the frozen corpora, and every earlier record (`VERIFICATION.md`, `PUBLIC-DEV-VERIFICATION.md`, the files at the top level of `reports/`, `tests/test_audit_regressions.py`). No sealed dataset was made, no LLM was run, and no confirmatory run was made.

| Commit | Content |
|---|---|
| `a3d35a053eecccd5f0105a2150032d037d828dfb` | regression tests for the six items, written and committed before any fix |
| `792400f842727949e15009489bd8d7c615046cc4` | all fixes, the seventh investigator and the work-accounting probe |
| `a6c28c714b6a7427f77070c2888b1ef22df91d5e` | the seven-system records, tests on the committed reports, one more deliberate breakage, and a correction to the probe. **This is the commit that was verified.** |
| later commits | documentation only |

`tests/test_second_audit_regressions.py` holds 33 tests. On `46864a7`, its 27 finding tests failed and its 4 controls and 2 known-limit tests passed (48 failures and 15 errors, counting sub-cases). On `a6c28c7`, all 33 pass. The file is the same in all three commits (SHA-256 `ce3cab0f9f170e5fa203b30df11d805219d7ec3cc18ce4f39095f1fb541d8d0f`).

`tests/test_second_audit_additions.py` holds 4 more tests that were written while the fixes were being made. On `46864a7`, 3 failed and 1 control passed. They came after the tests-only commit, so they say less about what was known beforehand.

The measured results are in [SECOND-AUDIT-VERIFICATION.md](SECOND-AUDIT-VERIFICATION.md).

### Second-audit matrix

| # | Item | Reproduced on `46864a7` | Status |
|---|---|---|---|
| S1a | Settings that contradict the files were accepted | yes, 18 of 18 cases | fixed |
| S1b | Settings that fit the files but were not the ones used were accepted; nothing rebuilt the world | yes, 5 of 5 cases, and 5 of 5 changes to seed, canary and search record | fixed by rebuilding; **settings that give the identical world still need the external hash** |
| S1c | No confirmatory mode, and no requirement for a commitment kept elsewhere | yes | added; **the program cannot check custody** |
| S2 | Malformed settings crashed the evaluator | yes, a traceback for 4 of 4 family values | fixed; errors nobody foresaw are refusals too |
| S3 | Individual results were not kept | yes | fixed |
| S4 | No conventional baseline used the clash signal | yes | added as a seventh system; the six others are unchanged |
| S5 | The budgets that bind are self-reported | yes, and they still are | **not fixed.** Proposal only |
| S6 | Verification | | done; failures are listed below |

### S1. Ground-truth configuration integrity

- **Reproduced:** yes.
  - `check_truth` accepted all 18 settings that the packet contradicts: record bounds too low and too high, distinct-input bounds too low and too high, five wrong layer lists, three wrong fan-in ranges, noise at 0 and at 100 percent, faults at 0 and at 100 percent, and open laws at 0 and at 100 percent. The evaluator process returned exit code 0 for the three that were tried through it.
  - Five settings that fit the packet but were not used were accepted. So were another seed, a private seed, another canary and two changed search records.
  - There was no `--mode`, and `scores.json` did not say what kind of run it was.
- **Cause:** `validate_config` checked the settings against their own format and ranges. Nothing compared them with the packet or the truth, and nothing ran the generator again.
- **Fix:**
  - `_check_settings` in `genesis/private/truth.py` holds each setting against what the two files contain. The table is in section 3 of [DESIGN.md](DESIGN.md).
  - **Probabilistic settings.** A chance of 0 or 100 percent is deterministic and is enforced. A chance strictly between is checked for its range only. Observed shares are never compared with it, because any mix of outcomes can occur under such a chance. One deliberate breakage adds exactly that comparison, and the tests refuse it because honest worlds are then rejected.
  - **Regeneration.** `genesis/evaluator/regenerate.py` rebuilds the world from the recorded seed and settings and compares packet and truth byte for byte. The generator records how many designs it tried for each law, and the rebuild stops there, so wrong settings cannot start a search of their own. That number may not exceed the generator's own limit of 200,000.
  - **Commitment.** `--mode confirmatory` is refused unless `--truth-sha256` is given and matches, `--commitment-ref` says where the hash was kept, and the seed is not a public development seed. `scores.json` records the mode, the note, and whether the hash and the rebuild matched. The one-step `genesis.benchmark` offers no confirmatory mode, because it makes and scores a world in one go.
- **Tests:** `S1SettingsIntegrity` (6), `S1Commitment` (5), `S1PublicSeeds` (1), `S1Regeneration` (1, added later), two `Controls` on honest files and on honest worlds of every shape, and 13 deliberate breakages.
- **Result:** every case above is refused. Where a case was tried through the evaluator process, the exit code was 2 and no report was left. All 220 worlds of the characterization were accepted, and each record says that the rebuild matched. Each also says that the hash matched, but in a development run one script makes the hash and passes it on, so that shows only that the check runs.
- **Remaining risk:**
  - Two settings can give the very same world. At dev seed 1, faults drawn from 20 to 61 percent give the packet that 20 to 60 gives. Only the hash kept elsewhere tells the two truth files apart. `KnownLimits` demonstrates this.
  - The program checks that a hash and a note were supplied. It cannot check who held the hash or when. Confirmatory mode was exercised only on a synthetic seed that is published in the test file.
  - A rebuild shows that the world follows from its seed. It does not show when the seed was chosen.
  - The evaluator now imports the generator. An error in the generator would be repeated by the rebuild, not caught by it.
  - A hostile truth file can keep the evaluator busy for up to 200,000 designs per law before it is refused.

### S2. Error handling

- **Reproduced:** yes. A list or an object in place of a family name ended the evaluator with `TypeError: unhashable type: 'list'` or `'dict'`, a traceback and exit code 1. Exit code 1 otherwise means "some answer was invalid", so a crash could be read as a scored run. A missing packet or truth file, a directory in place of a file and an existing report directory ended the same way.
- **Cause:** family names were used as dictionary keys before their type was checked. File errors were not caught at all.
- **Fix:** every setting is checked for type before use. All refusals leave through one path and are printed as `integrity check failed: ...` with exit code 2. An error that no check foresaw is caught as well, labelled `unexpected` with its type, and is a refusal. A report that cannot be written completely is removed.
- **Tests:** `S2ErrorHandling` (3), `S2FailClosed` (2), `S2Robustness` (2), `S2Unforeseen` (2, added later), and 5 deliberate breakages. `S2Robustness` puts nine wrong values at each position of the truth file and of the packet, one at a time, more than 400 changed files each. Every one must be refused, and by a check that names the problem, not by the catch-all.
- **Result:** no traceback and no exit code 1 in any of these cases.
- **Remaining risk:** the sweep covers one law, one record and one claim in full and relies on the checks treating the others alike. The catch-all is a net, not a proof that every malformed input has its own check.

### S3. Experimental records

- **Reproduced:** yes. `genesis.characterize` wrote totals per profile and the packet and truth hashes of each world, but not the scores of each system on each world. A total could not be recomputed by a reader.
- **Fix:** the characterization now writes four files, described in section 6 of [DESIGN.md](DESIGN.md).
  - `records.jsonl` has one line per world: profile, seed, the evaluator's `scores.json` unchanged, and for every system the outcome, exit code and hashes of answer, stderr and input, with the limits and the hash of the staged code. The scores carry the mode, the packet and truth hashes, the settings with their hash and profile name, the allowances, and every system's metrics, verdicts, execution status and reported work.
  - `measurements.jsonl` has wall time, CPU time and peak memory for every run. It is kept apart because it is not reproducible.
  - `results.json` and `tables.md` are computed from `records.jsonl` and nothing else. `--rebuild` does this again from the records, and `--verify` refuses a folder whose totals do not follow from its records byte for byte.
- **Tests:** `S3Records` (4), `test_reports.Records` (3), `test_reports.CommittedReports` (4), and 6 deliberate breakages. `CommittedReports` checks the files in `reports/second-audit/`: the totals follow from the records, every world and system is there, and worlds regenerated from their seeds give the recorded hashes and scores.
- **Result:** 220 records and 1,540 runs. Two complete runs gave identical records, totals and tables. The measurements differed, as expected.
- **Remaining risk:** the records repeat what the evaluator wrote. `--verify` shows that totals follow from records, not that the records are true. For development seeds anyone can run the characterization again and compare.

### S4. Stronger conventional baseline

- **Reproduced:** yes. No registered system searched laws with clashing records first (R14, and the remaining risk under F5 above).
- **Fix:** `table_conflict`, in `genesis/investigators/table_conflict.py` (50 lines). It orders laws by the number of clashing pairs of rows, most first, and then runs the table's own rule search and tracer, imported unchanged. It pays one traversal unit for each pair of rows it compares, and it traces first, so it never traces less than the table. It is registered like the others, so the runner gives it the same packet bytes, sandbox and limits. Section 4 of [DESIGN.md](DESIGN.md) has two tables that state what differs from `table` and from `rhizome`.
- **The six existing investigators are unchanged.** No file of theirs was edited. Registering the seventh changed two lines in `genesis/investigators/__main__.py` and one in `genesis/contract/packet.py`. For all 220 worlds, the packet, the truth file and the six answers have the same hashes as those computed by the code at `46864a7`: 220, 220 and 1,320 hashes.
- **Tests:** `S4ConventionalBaseline` (4), `test_investigators.ConflictTable` (3), `Controls.test_the_original_six_investigators_answer_as_before`, and 4 deliberate breakages. A fifth, counted under S3, changes the order in which `table_conflict` searches and must be noticed by the committed records.
- **Result,** pooled over dev seeds 1 to 10:
  - The scores of `table_conflict` differ from those of `table` only under the two tightest inference allowances. Its reported traversal work is higher wherever there are pairs to compare. Conflict F1 is 0.975 against 0.881 at 2 percent and 0.688 against 0.494 at 1 percent. Rules recovered are 67 against 65 of 80 at 2 percent and **31 against 34 at 1 percent, where it is behind the plain table.**
  - `rhizome` is ahead of `table_conflict` on no scored metric in any of the 22 profiles. World by world, it never wins on rules, conflict F1 or exact tracing (0 wins, 197 ties, 23 losses; 0, 189, 21; 0, 200, 20). Over all seven scored metrics it wins once, on claim labels in one world, ties 1,345 times and loses 174 times.
  - The chain diagnostic is not scored. There `rhizome` is above `table_conflict` in 15 profiles, equal in 2, below in 1, and 4 have nothing to compare. Seven of the 15 are the same eleven pairs of the baseline worlds, where the difference is one pair.
- **Remaining risk:** this is one implementation. A symbolic solver with the same ordering was not written, and a better use of the signal may exist. `table_conflict` and `rhizome` differ in many things at once, so a difference between them does not isolate a mechanism. Ten small worlds per profile, and no significance is claimed.

### S5. Computational fairness

- **Status: not fixed.** An investigator that does all of its work and reports none is still accepted with full marks. `KnownLimits.test_under_reported_work_is_accepted_and_earns_full_marks` passes on `46864a7` and on `a6c28c7`.
- **Delivered:** [WORK-ACCOUNTING-PROPOSAL.md](WORK-ACCOUNTING-PROPOSAL.md) compares a CPU budget enforced from outside, operations counted by the harness, and metered execution. `reports/work_accounting_probe.py` supplies the figures.
- **What the probe shows on dev seeds 1 to 3:**
  - For all 21 pairs of system and world, work of 14,288 to 40,086 units reported as 0 was accepted as valid and scored 8 of 8 rules, 42 of 42 claims and F1 1.0 under an allowance of zero.
  - One unit is not one amount of computation. `symbolic` reports 59 percent more units than `table` and executes about half as many bytecode instructions.
  - CPU time is not repeatable at this scale. Between two runs of the same 1,540 jobs it differed in 1,517, by a median of 20 ms.
- **Remaining risk:** everything that separates the systems rests on self-reported numbers. Nothing in the proposal is implemented or enforced, and its options C2 and C3 are described from documentation, not from experiments here.

### S6. Verification

- Each finding was reproduced on `46864a7` before any fix, with the test file that was committed first.
- Regression, integration, isolation and breakage tests were run on a clean export of `a6c28c7`. `tests/mutants.py` now breaks the harness in 57 ways: the 29 from before and 28 new ones (13 for S1, 5 for S2, 6 for S3, 4 for S4).
- Commands, counts, hashes and timings are in [SECOND-AUDIT-VERIFICATION.md](SECOND-AUDIT-VERIFICATION.md).

### Failures during this pass

1. **A false statement in a committed file.** The probe as committed in `792400f` said that two processes produce the same instruction counts. They do not unless the string hash seed is fixed: without it, 21 of 21 counts differed between two processes. `a6c28c7` corrects the probe and keeps both earlier outputs in `reports/second-audit/unseeded-probe-792400f/`, with a test that asserts the disagreement.
2. **Two deliberate breakages were not noticed at first.** Tests in `test_scorer` and `test_reports` were tightened until all were noticed. No harness code was changed for this. The output of that first run was not kept, so the names of the two are not on record.
3. **The instruction counter can miss a first run.** On Python 3.12.3 the first counted run of one system returned 0 instructions. The probe now counts each solve three times and reports the first separately.
4. **A helper script failed once.** The script that computes hashes with the code at `46864a7` first stopped with `ModuleNotFoundError` because of a wrong path, and wrote an empty file. It was run again with the path set.
5. **Windows cannot run the sandbox.** 19 tests are skipped there for that reason. Linux is the platform of record.
6. **Report tests fail inside the restricted command sandbox of the development machine** with `PermissionError` when temporary folders are removed. They pass outside it. This is a property of that sandbox, not of the harness.
7. **One more test was skipped on Windows.** The private-world test skips itself when the temporary folder is inside a git worktree, which is the case on the development machine. With the temporary folder set elsewhere it passed on Windows, and it passed in the Linux run.

### Statements above that no longer hold

The first remediation is kept as it was written. These sentences in it are out of date.

| Where | Sentence | What holds now |
|---|---|---|
| F1 | "The number is now six" | Seven. `table_conflict` was added. |
| Matrix F2, and F2 remaining risk | "a coherent forgery passes without the hash, and a test demonstrates this" | The consistency checks alone still pass it, and that test still passes. The evaluator now also rebuilds the world and refuses such a file without any hash. What still needs the hash is a file whose settings give the identical world. |
| F3 remaining risk | "the six programs in this repository" | Seven. |
| F5 result | "six systems run on identical packets" | Seven. |
| F5 remaining risk | "no conventional baseline searches laws with clashing records first" | `table_conflict` does. On dev seeds 1 to 10, `rhizome` is ahead of it on no scored metric. |
| F6 result | "zero traced claims for all six" | For all seven. |
| F8 fix | "`genesis.characterize`, which reports every profile, seed and system" | It reported totals. The individual scores are kept since `792400f`. |
| F8 result | "the ceiling remains in 16 of 22 configurations" | Still 16 of 22, now with seven systems. |
| Decision 3 | "Whether work must be measured from outside" | Still open. A proposal now compares the options. |
| Decision 4 | "Whether to add a table or symbolic system that searches laws with clashing records first" | A table was added. A symbolic one was not. |
| Decision 7 | "Who stores the truth hash, and where" | Still open. Confirmatory mode now requires the hash and a note of where it was kept. |

### Decisions left to the owner after the second audit

1. **Difficulty.** As before: which configuration to use, by a criterion fixed in advance that does not mention any system's rank.
2. **Values as a shortcut.** As before. Nothing in this pass changes it.
3. **Work accounting.** Which option of the proposal to pursue, if any, and whether confirmatory mode should refuse to run until work is measured from outside. Behind it is a question that is not technical: equal abstract operations, or equal machine effort.
4. **Conventional baselines.** Whether `table_conflict` is a sufficient control, or whether a symbolic solver with the same ordering, or an independent implementation, is needed first.
5. **Chain quality.** As before. It is the only measure of answer quality on which `rhizome` is ahead of `table_conflict` in the total of any profile, and it is not scored.
6. **Representation.** As before: whether edge weighting on this task represents Rhizome fairly. The architectural research that is being done separately may answer this.
7. **Custody of the commitment.** Who stores the truth hash, where, and how a reader can check when it was stored.
8. **Identical worlds.** Whether settings that cannot change the world should be brought to one canonical form, so that the rebuild alone can tell truth files apart.
