# Second-audit verification report

**Software verification only, on public development seeds and synthetic fixtures. Not evidence that any system reasons better than another.** No LLM was run, no sealed dataset exists and no confirmatory experiment was done.

This report covers the version after the second audit. The two earlier records, [VERIFICATION.md](VERIFICATION.md) and [PUBLIC-DEV-VERIFICATION.md](PUBLIC-DEV-VERIFICATION.md), are unchanged. The last section lists the statements in them that no longer hold. What was changed and why is in [REMEDIATION.md](REMEDIATION.md#second-audit).

## Revision

| Item | Value |
|---|---|
| Code verified | `a6c28c714b6a7427f77070c2888b1ef22df91d5e` |
| Audited commit | `46864a70d0f878faa1649685ed2e93aa859f5ce1` |
| Branch | `research/genesis-phase-zero`, draft PR #10 |
| Base | `main` at `ab503eb2fce7f776974b960b5fa43da4bad98c54` |
| Date | 31 December 2026 |

Later commits add only documentation.

- Unless a row says otherwise, everything was measured on a clean export of the harness folder at the verified commit: 78 files.
- The files in `reports/second-audit/` were made on an export of `792400f842727949e15009489bd8d7c615046cc4` and were made again on the verified commit, with the result in the table below.
- The 22 configurations and the ten seeds are those of the first remediation. None was changed.
- `genesis/investigators/table_conflict.py` has been the same file since it was first committed in `792400f`. The characterization of all 220 worlds was first run after that commit.

## Environment

| | Linux (full verification) | Windows (no sandbox) |
|---|---|---|
| System | Ubuntu 24.04 under WSL2, kernel 6.18.58.1, x86_64, 12 cores | Windows, x86_64 |
| Python | 3.12.3 | 3.14.11 |
| Packages | none beyond the standard library | none beyond the standard library |

CI repeats the tests, the breakage check and the benchmark on Python 3.11 and 3.12. Its results are attached to the pull request and are not part of this report.

## Commands and results

Run from `research/genesis/phase_zero`. On Linux, `GENESIS_REQUIRE_ISOLATION=1` was set throughout, so a missing sandbox would have been a failure and not a skip.

### Reproduction before the fix

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_second_audit_regressions` on `46864a7` | 33 run: the 27 finding tests failed, the 4 controls and the 2 known-limit tests passed. Counting sub-cases, 48 failures and 15 errors |
| `python3 -m unittest tests.test_second_audit_additions` on `46864a7` | 4 run: 3 failed, the 1 control passed |
| both on the verified commit | 37 run, all passed, as part of the full suite below |

The first file was committed alone in `a3d35a0`, before any fix, and is the same file in every later commit. The second was written while the fixes were being made.

### The verified commit

| Command | Result |
|---|---|
| `python3 -m unittest discover -s tests -t . -v` (Linux) | 186 run, 185 passed, 1 skipped (it covers platforms without the sandbox). 451 s |
| `python3 -m tests.mutants` (Linux) | exit 0: all 57 deliberate breakages caught; 5 file and network attacks still blocked without the system-call filter; 1 control behaved as expected. 9 min 8 s |
| `python -m unittest discover -s tests -t .` (Windows) | 186 run, 166 passed, 20 skipped: 19 need the Linux sandbox and 1 is explained under Failures. 514 s |
| `python -m unittest tests.test_generator.CommandLine -v` (Windows, temporary folder outside any git worktree) | 2 run, 2 passed, among them the test skipped in the row above |
| `python3 -m genesis.characterize --verify reports/second-audit` | exit 0: the totals of all 220 worlds follow from the records |
| `python3 -m genesis.characterize --rebuild reports/second-audit/records.jsonl --out DIR` | `results.json` and `tables.md` identical to the committed files byte for byte |
| `unshare -rn python3 -m genesis.benchmark --dev-seed 1 --truth-sha256 fd89b8b1... ...`, twice | exit 0 both times, all seven answers valid, commitment matched, rebuild matched. Packet, truth, `scores.json` and the seven answers identical byte for byte. `runtime.json` and `run.json` differ: they hold the timings |
| the same without `--truth-sha256`, as CI runs it | exit 0. `scores.json` says that no commitment was supplied and that the rebuild matched |
| the same benchmark on an export of `46864a7` | `scores.json` has the hash recorded in the earlier report. Packet, truth and the six answers are identical byte for byte to those of the verified commit |
| `python3 -m genesis.characterize --out DIR` | exit 0: 220 worlds and 1,540 runs, every run `ok`. `records.jsonl`, `results.json` and `tables.md` identical to the committed files byte for byte. `measurements.jsonl` different, as expected. 10 min 6 s |
| `python3 -m genesis.controls --out FILE` | exit 0: identical to `reports/controls.json` byte for byte. 3 min 10 s |
| `PYTHONHASHSEED=0 python3 -m reports.work_accounting_probe --records reports/second-audit --out FILE` | exit 0. Everything it counts, and its summary of the committed measurements, is identical to `reports/second-audit/work-accounting-probe.json`. The CPU times and the three instruction counts without a fixed seed, which it measures itself, differ, as expected. 5 min 58 s |
| `python3 -m reports.posthoc_probe --out FILE` | exit 0: identical to `reports/posthoc-probe.json` byte for byte. 2 min 3 s |

### Runs on `792400f`, before the verified commit

| Command | Result |
|---|---|
| `python3 -m genesis.characterize --out DIR`, twice | 220 worlds and 1,540 runs each, every run `ok`. `records.jsonl`, `results.json` and `tables.md` identical byte for byte. `measurements.jsonl` different. 10 min 30 s and 10 min 26 s. These are the committed files |
| `python3 -m genesis.controls --out FILE` | identical to `reports/controls.json` byte for byte. 3 min 49 s |
| a script that computes hashes with the code at `46864a7`, for the same 220 worlds | 220 packets, 220 truth files and 1,320 answers of the six existing systems have the hashes that are in `records.jsonl` |

## Hashes

| Dev seed 1, baseline | SHA-256 |
|---|---|
| `packet.json` | `6a09e2a9fcfb41e39c4caf8925db6fc426560d537a56fa864bf5d4ea4ad2657b` |
| `truth.json` | `fd89b8b182f17482b3a0468fc31707058279f7b2517b3820396fa78e1cda27ba` |
| settings | `a1dd060420502f590365ae91acb75ccaa85b0b0a8bec843659da2a2ad927b114` |
| `scores.json`, commitment supplied | `e02743b67e27662ea97f227c9d4f58b50882ef00048721328444bc966b3e0369` |
| `scores.json`, no commitment supplied | `774d404c07257bf3145a1b143ec7417a177f008c8b0602bd9a25e4b63d369c88` |
| `scores.json` written by the code at `46864a7` | `957272c69f065975ccef0d9d77376352e761b65902d04c5c1453df11d2ea498c` |
| code staged for investigators | `de22ce4533948d88f3d8992cfc98dc436cac2f9d2fcfe1d360772258bf0ded3b` |

- Packet and truth are the same as before the audit.
- `scores.json` has changed. It now holds seven systems, the mode, and whether the hash and the rebuild matched. Its schema is `genesis.scores/3`.
- The staged code has changed, because it now contains the seventh investigator and the line that registers it. It was `591bc63d4aa831cb93aa991ff1b8fa815bb87d2f5adefd9188f77b35e129c0e2`.

| Answer, dev seed 1, baseline | SHA-256 | Same as at `46864a7` |
|---|---|---|
| `table.json` | `5dc96af98240df09c6ab0d44c40eaf5662751345cebd711db4c653dcd1bcc004` | yes |
| `table_conflict.json` | `e2f8a36693d758787b5dc14477d28bdebfde6c456ff8e4b0bf5181a8ab09bfea` | new |
| `symbolic.json` | `3f82670468dc4a7b4b5fa73c86329e3cc9448507ec7c4ddf7c5e5ea9ffa7d04e` | yes |
| `graph.json` | `6c083e9e5a6a8b8db7bef380320433d5515bcf5a5a53bb1902ad0f0a77ed3591` | yes |
| `graph_degree.json` | `c4ca115acf14de63b9285e37869ace404fac3d771cdadf9a2b6c5559188e45d6` | yes |
| `rhizome.json` | `1e4cbb90755581dd26a174bbd9a1748133cb6580a32fce6a8725139efb70be35` | yes |
| `rhizome_shuffled.json` | `63a1cd75e0eff8a9193cbd0a7ced72e41d20f447fb9c277d9261ad13f5056b69` | yes |

| Artifact in `reports/second-audit/` | Content | SHA-256 |
|---|---|---|
| `records.jsonl` | one line per world: the evaluator's scores for every system, outcomes, limits and hashes | `0b46a7d0c033228676550f8f7e744ab2fafc938acbdf22e316b1a2a5bf9ac0b3` |
| `results.json` | totals for every configuration and system, computed from the records | `afad022a337ad5bb811cb9bc6dc823229eba7b48df637676a5da8df010e31bc7` |
| `tables.md` | the same as tables | `0450faf128a44355646a5587707072cfeb9880146eb9a211e25a83d245e52adf` |
| `measurements.jsonl` | CPU, wall time and memory per run; not reproducible | `98b566d295e9d1e0f9c43c1ce7ed78ba8033dfa9a9c9d0f3efdfe2b130011763` |
| `measurements-run2.jsonl` | the same from the second run | `3e545c4249c2865f7a261cd01729437eb9568ded929321d0d8ff65e991f57759` |
| `work-accounting-probe.json` | probe, Python 3.12.3, Linux, string hash seed 0 | `7487a51a5ad18f2f9f85f47dad58136e6499388a937a351fb330220e2d038b82` |
| `work-accounting-probe-process-2.json` | the same in a second process | `113b69ae69de138a8e1f8fcf7f4a1bfc9af9b0f699fbc1dd4292c2ccbb189c2a` |
| `work-accounting-probe-py314-windows.json` | probe, Python 3.14.11, Windows, string hash seed 0 | `67a79d1e0f68191d7bc321f4d41cede83e0c4a42715dd1191d34123ef6704615` |
| `unseeded-probe-792400f/process-1.json` | the earlier probe, without a fixed seed | `881385db20ee3791742fd3783739e209a0406e784d6cfcc28c28e450f7cb8c43` |
| `unseeded-probe-792400f/process-2.json` | the same in a second process | `dc641892ec1fa805d88645118ac8043168f66e3a072d1567bee79854b07c8038` |

| Earlier record, not changed in this pass | SHA-256 |
|---|---|
| `VERIFICATION.md` | `c92cbf8773fb34bea661f97df9f78b42a5b3b6ddb263e32863d05f4303c862a0` |
| `PUBLIC-DEV-VERIFICATION.md` | `7464c817e02b86f419861352a597cd6d826659dc126f71cc39f2d29ba1a497a5` |
| `tests/test_audit_regressions.py` | `0db85ac82c9a0074a3a364bfbc0859525b570867f987b8be68265c2556368854` |
| `tests/test_second_audit_regressions.py`, since `a3d35a0` | `ce3cab0f9f170e5fa203b30df11d805219d7ec3cc18ce4f39095f1fb541d8d0f` |

No file at the top level of `reports/` and no file outside `research/genesis/phase_zero` differs between `46864a7` and the verified commit.

## Dev seed 1, baseline

All seven systems scored 1.000 on conflict F1, exact tracing and rule recovery.

| System | Inference work | Traversal work | CPU, first run | CPU, second run |
|---|---|---|---|---|
| table | 15,434 | 315 | 210 ms | 193 ms |
| table_conflict | 15,434 | 423 | 189 ms | 219 ms |
| symbolic | 34,082 | 278 | 189 ms | 136 ms |
| graph | 34,363 | 315 | 281 ms | 290 ms |
| graph_degree | 39,449 | 571 | 284 ms | 289 ms |
| rhizome | 35,549 | 571 | 281 ms | 329 ms |
| rhizome_shuffled | 39,515 | 571 | 303 ms | 299 ms |

Allowances: 629,893 inference and 7,015 traversal. Work is self-reported. The work figures of the six existing systems are those of the earlier report. The CPU times are from the two characterization runs.

## Difficulty characterization

22 configurations, dev seeds 1 to 10, seven systems: 220 worlds and 1,540 runs.

- Every run finished with outcome `ok` and exit code 0. No crash, no timeout, no invalid answer.
- 1,470 answers were scored as answered and 70 as abstained. The 70 are the seven systems on the ten worlds with no allowance.
- **No system gave a wrong rule in any world.** Of 12,320 verdicts, 11,060 are correct and 1,260 are unresolved.
- The complete tables, with wins, ties and losses for each comparison, are in [reports/second-audit/tables.md](reports/second-audit/tables.md). Every figure below can be recomputed from `records.jsonl`.
- For the six systems that existed before, every total and every paired comparison is identical to the one in `reports/difficulty.json`: 132 totals and 88 comparisons.

### Where all systems tie

- **In 16 configurations all seven score 1.000 on every scored metric:** the baseline, every hypothesis, sparsity, noise, contradiction, ambiguity and chain profile, and the mild allowances (10 percent inference; 20 and 10 percent traversal). Where there are no faults, conflict F1 has nothing to measure.
- **With no allowance, all seven score 0** and are reported as abstaining.

### Tight inference allowance

Pooled over 10 worlds. Exact tracing stays at 1.000 for all.

| Allowance | Metric | table | table_conflict | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|---|
| 5% | Rules | 1.000 | 1.000 | 0.938 | 0.963 | 0.912 | 0.925 | 0.887 |
| 5% | Conflict F1 | 1.000 | 1.000 | 0.975 | 0.930 | 0.966 | 0.975 | 0.939 |
| 2% | Rules | 0.812 | 0.838 | 0.537 | 0.412 | 0.362 | 0.375 | 0.362 |
| 2% | Conflict F1 | 0.881 | 0.975 | 0.659 | 0.436 | 0.565 | 0.674 | 0.530 |
| 1% | Rules | 0.425 | 0.388 | 0.325 | 0.225 | 0.188 | 0.175 | 0.200 |
| 1% | Conflict F1 | 0.494 | 0.688 | 0.329 | 0.151 | 0.257 | 0.306 | 0.282 |

- One of the two tables is best on every row. The six columns that existed before are unchanged from the earlier report.
- **`table_conflict` against `table`.** Its conflict F1 is higher at 2 percent (6 wins, 4 ties, 0 losses) and at 1 percent (9, 0, 1). Its rule recovery is higher at 2 percent in total (67 against 65 of 80; 4 wins, 4 ties, 2 losses) and **lower at 1 percent (31 against 34; 2 wins, 3 ties, 5 losses).** At 5 percent the two are equal in every world.
- **`rhizome` against `table_conflict`.** Rhizome wins in no world on rules or conflict F1 at any of the three levels. Rules: 0 wins, 6 ties, 4 losses at 5 percent; 0, 0, 10 at 2 percent; 0, 1, 9 at 1 percent. Conflict F1: 0, 7, 3; 0, 1, 9; 0, 1, 9.
- **`rhizome` against the other graph systems,** as in the earlier report. It finds more contradictions than the ordinary graph at 2 percent (9 wins, 1 tie, 0 losses) and recovers fewer rules (3, 2, 5). Against `graph_degree` and `rhizome_shuffled` its conflict F1 is higher in total at each level. At 1 percent it wins 2 and loses 2 worlds against the shuffled control on conflict F1 and recovers fewer rules than it (14 against 16).

### Tight traversal allowance

Rules and conflict F1 stay at 1.000 for all.

| Allowance | Exact tracing: table | table_conflict | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|
| 5% | 0.971 | 0.971 | 1.000 | 0.971 | 0.248 | 0.248 | 0.248 |
| 2% | 0.391 | 0.391 | 0.274 | 0.391 | 0.000 | 0.000 | 0.000 |

- `table_conflict` traces before it compares rows, so its tracing equals the table's in every world.
- The weighted systems lose to the table, to `table_conflict` and to the ordinary graph in all 10 worlds at both levels. They weigh edges before they trace, and that uses up the allowance.

### Paired by world, all 22 configurations

Wins, ties and losses of the first system over 220 worlds. For conflict F1, 10 worlds have nothing to measure.

| Comparison | Rules | Conflict F1 | Exact tracing |
|---|---|---|---|
| rhizome vs table_conflict | 0, 197, 23 | 0, 189, 21 | 0, 200, 20 |
| table_conflict vs table | 6, 207, 7 | 15, 194, 1 | 0, 220, 0 |
| rhizome vs rhizome_shuffled | 10, 202, 8 | 10, 196, 4 | 0, 220, 0 |
| rhizome vs graph_degree | 7, 207, 6 | 9, 200, 1 | 0, 220, 0 |
| rhizome vs graph | 6, 202, 12 | 17, 191, 2 | 0, 200, 20 |

Over all seven scored metrics, `rhizome` against `table_conflict` has 1 win, 1,345 ties and 174 losses, and 20 cases with nothing to measure. The one win is on claim labels in one world. In the total of a configuration, `rhizome` is ahead of `table_conflict` on no scored metric.

### Work at full allowance

Thirteen configurations leave the allowance at its full size.

- `table` and `table_conflict` report the same inference work in all thirteen, and less than every other system.
- `table_conflict` reports more traversal work than `table` in all thirteen: 4,491 against 3,423 units in the baseline. That is the price of comparing rows.
- `rhizome` reports more of both than `table_conflict` in all 10 baseline worlds: 2.24 times the inference work and 1.33 times the traversal work in total.
- As before, `rhizome` reports less inference work than `graph_degree` in 8 of 10 baseline worlds and more than `graph` in 7 of 10. Its total there is 331,792 against 328,356.
- Pooled over a configuration, no system used more than 14.9 percent of its inference allowance or 12.8 percent of its traversal allowance. In a single world the highest shares were 25.0 and 14.6 percent.

### Chain diagnostic

This is not scored, and the task does not ask for it. It counts chains that avoid other false records, among pairs where there is a choice.

| Profile | Pairs | table | table_conflict | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|---|
| baseline | 11 | 0.727 | 0.727 | 0.727 | 0.636 | 0.636 | 0.818 | 0.636 |
| rules-few | 17 | 0.824 | 0.824 | 0.529 | 0.824 | 0.765 | 0.765 | 0.824 |
| faults-max | 26 | 0.885 | 0.885 | 0.615 | 0.769 | 0.577 | 0.885 | 0.654 |
| chains-deep | 75 | 0.787 | 0.787 | 0.613 | 0.827 | 0.840 | 0.947 | 0.787 |
| chains-wide | 219 | 0.735 | 0.735 | 0.571 | 0.653 | 0.763 | 0.913 | 0.717 |

- `table_conflict` uses the table's tracer, so its column equals the table's.
- Against `table_conflict`, `rhizome` is above in 15 configurations, equal in 2 (`faults-max`, `open-rare`), below in 1 (`rules-few`, 13 against 14 of 17), and 4 have nothing to compare.
- Seven of the 15 are the same eleven pairs of the baseline worlds, where the difference is one pair (9 against 8 of 11). In `traversal-5` the two systems are compared on different sets of pairs (3 of 3 against 8 of 11), because Rhizome traces fewer claims there.
- The differences that rest on more than a few pairs are in `chains-deep` (71 against 59 of 75) and `chains-wide` (200 against 161 of 219).
- This diagnostic resembles Rhizome's own objective, so it must not be read as an advantage in accuracy.

## Work accounting

The probe and its limits are described in [WORK-ACCOUNTING-PROPOSAL.md](WORK-ACCOUNTING-PROPOSAL.md). Nothing in it is enforced.

- **Under-reporting is accepted.** For all 21 pairs of system and world on dev seeds 1 to 3, work of 14,288 to 40,086 units that was reported as 0 was accepted as valid under an allowance of zero and scored 8 of 8 rules, 42 of 42 claims and conflict F1 1.0. The same system keeping to that allowance abstains with 0 of 8.
- **Units and instructions rank the systems differently.** `symbolic` reports 74,933 units against the table's 47,081 and executes 14.2 million bytecode instructions against 27.3 million.
- **Instruction counts depend on the string hash seed.** With the seed fixed at 0, two processes agreed on every count. Without it, two processes disagreed on 21 of 21.
- **CPU time is not repeatable at this scale.** Between the two characterization runs it differed in 1,517 of 1,540 runs, by a median of 20 ms and at most 316 ms.

## Resource use

| | Highest seen, first run | Highest seen, second run | Limit |
|---|---|---|---|
| CPU | 0.54 s | 0.63 s | 60 s |
| Wall time | 0.74 s | 0.72 s | 120 s |
| Memory | 15.7 MiB | 15.7 MiB | 512 MiB |

The limits on output are 4 MiB for the answer and 64 KiB for stderr. CPU, wall time, memory and output size are enforced from outside. None came close to binding. Inference and traversal work are self-reported, and those are still the only budgets that separated the systems.

## Failures

Everything that went wrong in this pass, including what was corrected.

1. **A false statement was committed and then corrected.** The probe in `792400f` said that two processes give the same instruction counts. Without a fixed string hash seed they do not. The verified commit corrects the probe, keeps both earlier outputs, and has a test that asserts the disagreement.
2. **Two deliberate breakages were not noticed at first.** Tests in `tests/test_scorer.py` and `tests/test_reports.py` were tightened until every breakage was noticed. No harness code was changed for this. The output of that first run was not kept, so the names of the two are not on record.
3. **The instruction counter missed a first run.** On Python 3.12.3 the first counted run of one system returned 0 instructions. The probe now counts each solve three times and reports the first separately.
4. **A helper script failed once** with `ModuleNotFoundError` because of a wrong path and wrote an empty file. It was run again with the path set.
5. **Windows cannot run the sandbox.** 19 tests are skipped there for that reason. Linux is the platform of record.
6. **The report tests fail inside the restricted command sandbox of the development machine** with `PermissionError` when temporary folders are removed. They pass outside it and on Linux.
7. **One more test was skipped on Windows.** `test_private_mode_with_a_published_synthetic_seed` skips itself when the temporary folder is inside a git worktree, because the generator refuses to write private worlds there. On the development machine the user's home folder holds a `.git` folder, and the temporary folder is below it. Run again with the temporary folder set to one outside any git worktree, the test passed on Windows. It also passed in the Linux run.

## Limitations

- **Under-reporting of work is not solved.** Every difference between the systems above rests on numbers that the investigators report about themselves. The proposal compares ways to change that. None is implemented.
- **The program cannot check custody of a commitment.** Confirmatory mode requires a hash and a note of where it was kept. Who held it, and since when, is outside the program. The mode was exercised only on a synthetic seed that is published in the test file.
- **Two different settings can give the identical world.** Then the rebuild cannot tell their truth files apart, and only the hash kept elsewhere can.
- **`table_conflict` is one implementation.** A symbolic solver with the same ordering was not written. It differs from `rhizome` in many things at once, so a difference between the two does not isolate a mechanism.
- **Ten small worlds per configuration, one author, many comparisons.** No significance is claimed for any difference above.
- **Configurations are not independent.** The allowance and chain profiles reuse the baseline's laws, and three worlds are identical across profiles, as the earlier report says.
- **The ceiling remains** in 16 of 22 configurations.
- **A shortcut in the values remains,** strongest for affine laws. Nothing in this pass changes the generator's worlds, and the shortcut controls give the same file as before.
- **The malformed-input sweep is not exhaustive.** It covers one law, one record and one claim at every position and relies on the checks treating the others alike.
- **Totals that follow from records are not thereby true.** `--verify` shows consistency. For development seeds the characterization can be run again and compared.
- The sandbox was exercised on one local kernel, plus the CI runners. Anything but x86_64 Linux is refused.
- The full risk list is in [DESIGN.md](DESIGN.md), and the open decisions are in [REMEDIATION.md](REMEDIATION.md#decisions-left-to-the-owner-after-the-second-audit).

## Statements in the earlier reports that no longer hold

Both earlier reports are kept as they were written.

| Report | Statement | What holds now |
|---|---|---|
| PUBLIC-DEV-VERIFICATION.md, limitations | "No conventional baseline searches clashing laws first" | `table_conflict` does. On dev seeds 1 to 10, `rhizome` is ahead of it on no scored metric. |
| PUBLIC-DEV-VERIFICATION.md, tight inference allowance | "The plain table is best on both metrics at every level" | Among the six systems of that report. With seven, `table_conflict` is above the table on conflict F1 at 2 and 1 percent and on rules at 2 percent. |
| PUBLIC-DEV-VERIFICATION.md, hashes | `scores.json` and the staged code | Both have new hashes, given above. Packet, truth and the six answers are unchanged. |
| PUBLIC-DEV-VERIFICATION.md, throughout | "six systems", "1,320 runs" | Seven systems and 1,540 runs. The results of the six are reproduced within them: all 132 totals per configuration and system and all 88 paired comparisons in `reports/difficulty.json` are identical in `reports/second-audit/results.json`. |
| PUBLIC-DEV-VERIFICATION.md, commands | 131 tests, 29 deliberate breakages | 186 tests, 57 deliberate breakages. |
| VERIFICATION.md | the whole report | It describes the version before the first audit. PUBLIC-DEV-VERIFICATION.md already says so. |
