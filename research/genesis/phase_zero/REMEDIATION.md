# Audit remediation

Response to the independent audit of `01173ca6fb9c9b879ce3c7ae96c87d1a0cf464c4`. Software verification only, on public development seeds and synthetic fixtures.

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
