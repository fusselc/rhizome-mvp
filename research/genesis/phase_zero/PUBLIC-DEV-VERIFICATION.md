# Public-development verification report

**Software verification only, on public development seeds. Not evidence that any system reasons better than another.** No LLM was run, no sealed dataset exists and no confirmatory experiment was done.

This report covers the version after the audit. The original record, [VERIFICATION.md](VERIFICATION.md), is unchanged and describes the version before it.

## Revision

| Item | Value |
|---|---|
| Code verified | `77137086aa4e1ede05301255d8e2257af570395c` |
| Audited commit | `01173ca6fb9c9b879ce3c7ae96c87d1a0cf464c4` |
| Branch | `research/genesis-phase-zero`, draft PR #10 |
| Base | `main` at `ab503eb2fce7f776974b960b5fa43da4bad98c54` |
| Date | 30 December 2026 |

Later commits add only documentation, `reports/` and the extra probe in it.

Everything was measured on a clean export of the verified commit. All settings, seeds and profiles were committed before the first measurement, and none was changed afterwards.

## Environment

| | Linux (full verification) | Windows (no sandbox) |
|---|---|---|
| System | Ubuntu 24.04.4 LTS under WSL2, kernel 6.18.58.1, x86_64 | Windows, x86_64 |
| Python | 3.12.3 | 3.14.11 |
| Packages | none beyond the standard library | none beyond the standard library |

CI repeats the tests, the breakage check and the benchmark on Python 3.11 and 3.12. Its results are attached to the pull request.

## Commands and results

Run from `research/genesis/phase_zero`.

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_audit_regressions` on `01173ca` | 24 run: the 22 finding tests failed, the 2 controls passed |
| the same on the verified commit | 24 run, all passed |
| `GENESIS_REQUIRE_ISOLATION=1 python3 -m unittest discover -s tests -t .` (Linux) | 131 run, 130 passed, 1 skipped (it covers platforms without the sandbox) |
| `python3 -m tests.mutants` (Linux) | all 29 deliberate breakages caught; 5 file and network attacks still blocked without the system-call filter; 1 control behaved as expected |
| `python -m unittest discover -s tests -t .` (Windows) | 131 run, 112 passed, 19 skipped |
| `unshare -rn python3 -m genesis.benchmark --dev-seed 1 --truth-sha256 fd89b8b1... ...` | exit 0, all six answers valid, commitment matched |
| the same benchmark again, without `unshare` | `scores.json` and all answers identical byte for byte |
| `python3 -m genesis.controls --out FILE`, twice | identical byte for byte |
| `python3 -m genesis.characterize --out DIR`, twice | `results.json` and `tables.md` identical byte for byte |
| `python3 -m reports.posthoc_probe --out FILE` on Windows and Linux | identical byte for byte |

## Hashes

| Dev seed 1, baseline | SHA-256 |
|---|---|
| `packet.json` | `6a09e2a9fcfb41e39c4caf8925db6fc426560d537a56fa864bf5d4ea4ad2657b` |
| `truth.json` | `fd89b8b182f17482b3a0468fc31707058279f7b2517b3820396fa78e1cda27ba` |
| `scores.json` | `957272c69f065975ccef0d9d77376352e761b65902d04c5c1453df11d2ea498c` |
| code staged for investigators | `591bc63d4aa831cb93aa991ff1b8fa815bb87d2f5adefd9188f77b35e129c0e2` |

| Artifact in `reports/` | Content | SHA-256 |
|---|---|---|
| `controls-01173ca.json` | shortcut controls on the audited generator | `1cc2ca8e7f9bfc65c58d849ccc1a6f717800625fc0974c308e3555b1e9657950` |
| `controls.json` | the same controls on the new generator | `3c8244498e56aee5788cc3d1bc0fc69d4d4155ff75826055d9f775c0f227a557` |
| `posthoc-probe.json` | stronger shortcut probe | `9aaf30d196b002a9ae15e930138e8cdcaf204620a49ecc3208a6487fbe25ba27` |
| `difficulty.json` | every profile and system, with packet and truth hashes for each world | `b0a40c760808296950b0285b50373a6a6a491ccf8b4d2f452f1ba8637d44a92f` |
| `difficulty.md` | the same as tables | `80cf8cc767f513d4ced097b28a748ba3772ba16448b4feec069c8237227a4561` |
| `difficulty-timings.json` | CPU, wall time and memory per run; not reproducible | `adc91feabc5e8dd9f4d17ce981ae68fc14f6125222a04a2cf9fb973c3bf77789` |

`controls-01173ca.json` was made by copying `genesis/controls.py` into a checkout of `01173ca` and running it there.

## Shortcut controls

How often can a law's status be guessed without fitting a rule? Models were trained on dev seeds 1001 to 1150 and tested on 1151 to 1300, 1,200 laws each. An AUC of 0.5 is chance. Standard errors come from resampling worlds.

| Predictor | Audited version, accuracy | New version, accuracy | New version, AUC |
|---|---|---|---|
| Always the more common status | 50.0% | 47.8% | |
| Coin | 49.8% | 49.9% | |
| Auditor's rule: four or fewer distinct inputs | 100% | 49.4% | |
| Learned from metadata | 100% | 49.8% | 0.517 ± 0.018 |
| Learned from value statistics | 99.3% | **55.3%** | **0.584 ± 0.014** |
| Learned from both | 100% | **55.8%** | **0.587 ± 0.016** |
| Post hoc, stronger model, metadata | not run | 51.1% | 0.515 ± 0.018 |
| Post hoc, stronger model, values | not run | **57.1%** | **0.605 ± 0.015** |
| Post hoc, stronger model, both | not run | **57.3%** | **0.618 ± 0.015** |

The audited shortcut is gone. A weaker one in the observed values is not.

**The average hides a strong case.** Among the 191 affine laws in the test set, the post hoc model guesses 74.3 percent correctly from values alone (AUC 0.809 ± 0.031), without being told the family. For the other families its AUC from values is between 0.54 and 0.64.

The post hoc model was added because the planned controls already showed this pattern. Its settings were fixed before its first run.

### Single features

Over all 300 seeds, on the new version:

| Label | Feature | AUC |
|---|---|---|
| Law status | arity, law order, record order, tolerance, connectivity, record, input and replicate counts | 0.49 to 0.53, all within two standard errors of chance |
| Law status | value variance (lower means open) | 0.389 |
| Law status | number of injected faults (hidden) | 0.504 |
| Law status | share of other laws in the world that are open (hidden) | **0.646** |
| Contradictory record | clashing replicates (intended evidence) | 0.825 |
| Contradictory record | number of records in its law (fewer means more likely) | **0.380** |
| Contradictory record | number of replicates (fewer means more likely) | 0.418 |
| Contradictory record | size of its value | 0.608 |
| Tainted claim | number of sources | **0.632** |
| Tainted claim | depth | 0.610 |

The new design introduced two of these. Varying the share of open laws by world makes statuses within a world correlated. Varying the number of records per law makes faults relatively more common in small laws.

## Dev seed 1, baseline

All six systems scored 1.000 on conflict F1, exact tracing and rule recovery.

| System | Inference work | Traversal work | CPU |
|---|---|---|---|
| table | 15,434 | 315 | 151 ms |
| symbolic | 34,082 | 278 | 143 ms |
| graph | 34,363 | 315 | 261 ms |
| graph_degree | 39,449 | 571 | 246 ms |
| rhizome | 35,549 | 571 | 251 ms |
| rhizome_shuffled | 39,515 | 571 | 248 ms |

Allowances: 629,893 inference and 7,015 traversal. Work is self-reported.

## Difficulty characterization

22 configurations, dev seeds 1 to 10, six systems: 1,320 runs. All finished, with no crash, timeout or invalid answer. The complete tables, including wins, ties and losses for each comparison, are in [reports/difficulty.md](reports/difficulty.md).

### Where all systems tie

- **In 16 configurations all six score 1.000 on every scored metric:** the baseline, every hypothesis, sparsity, noise, contradiction, ambiguity and chain profile, and the mild allowances (10 percent inference; 20 and 10 percent traversal). Where there are no faults, conflict F1 has nothing to measure.
- **With no allowance, all six score 0** and are reported as abstaining.

### Tight inference allowance

Pooled over 10 worlds. Exact tracing stays at 1.000 for all.

| Allowance | Metric | table | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|
| 5% | Rules | 1.000 | 0.938 | 0.963 | 0.912 | 0.925 | 0.887 |
| 5% | Conflict F1 | 1.000 | 0.975 | 0.930 | 0.966 | 0.975 | 0.939 |
| 2% | Rules | 0.812 | 0.537 | 0.412 | 0.362 | 0.375 | 0.362 |
| 2% | Conflict F1 | 0.881 | 0.659 | 0.436 | 0.565 | 0.674 | 0.530 |
| 1% | Rules | 0.425 | 0.325 | 0.225 | 0.188 | 0.175 | 0.200 |
| 1% | Conflict F1 | 0.494 | 0.329 | 0.151 | 0.257 | 0.306 | 0.282 |

- The plain table is best on both metrics at every level.
- Rhizome finds more contradictions than the ordinary graph (9 wins, 1 tie, 0 losses at 2 percent) but recovers fewer rules (3 wins, 2 ties, 5 losses).
- Against `graph_degree` and `rhizome_shuffled`, Rhizome's conflict F1 is also higher in total at each level. At 1 percent it wins 2 and loses 2 worlds against the shuffled control, and recovers fewer rules than it.
- No wrong rule was given. Laws were left unresolved.

### Tight traversal allowance

Rules and conflict F1 stay at 1.000 for all.

| Allowance | Exact tracing: table | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|
| 5% | 0.971 | 1.000 | 0.971 | 0.248 | 0.248 | 0.248 |
| 2% | 0.391 | 0.274 | 0.391 | 0.000 | 0.000 | 0.000 |

The weighted systems lose to the ordinary graph in all 10 worlds at both levels. They weigh edges before they trace, and that uses up the allowance.

### Work at full allowance

- The table uses the least inference work in every such profile.
- Rhizome uses less inference work than `graph_degree` in most worlds that have faults, but more than `graph` in 7 of 10 baseline worlds. Its total there is 331,800 against 328,400.
- Weighted systems always use more traversal work than the ordinary graph.
- No system used more than 15 percent of its inference allowance or 13 percent of its traversal allowance.

### Chain diagnostic

This is not scored, and the task does not ask for it. It counts chains that avoid other false records, among pairs where there is a choice.

| Profile | Pairs | table | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|
| baseline | 11 | 0.727 | 0.727 | 0.636 | 0.636 | 0.818 | 0.636 |
| rules-few | 17 | 0.824 | 0.529 | 0.824 | 0.765 | 0.765 | 0.824 |
| faults-max | 26 | 0.885 | 0.615 | 0.769 | 0.577 | 0.885 | 0.654 |
| chains-deep | 75 | 0.787 | 0.613 | 0.827 | 0.840 | 0.947 | 0.787 |
| chains-wide | 219 | 0.735 | 0.571 | 0.653 | 0.763 | 0.913 | 0.717 |

Rhizome's path weights do what they were built to do where chains are deep or wide. In `rules-few` it does worse than the ordinary graph. Other profiles have 16 pairs or fewer and are in the full tables. This diagnostic resembles Rhizome's own objective, so it must not be read as an advantage in accuracy.

## Resource use

| | Highest seen | Limit |
|---|---|---|
| CPU | 0.69 s | 60 s |
| Wall time | 0.73 s | 120 s |
| Memory | 15.7 MiB | 512 MiB |

CPU, wall time, memory and output size are enforced from outside. None came close to binding. Inference and traversal work are self-reported, and those are the only budgets that separated the systems.

## Limitations

- **Ten small worlds per configuration, one author, many comparisons.** No significance is claimed for any difference above.
- **Configurations are not independent.** The allowance and chain profiles reuse the baseline's laws. Three worlds are identical across profiles: seeds 4 and 9 of `open-rare` and seed 6 of `open-common` equal the baseline.
- **The ceiling remains** wherever the allowance is not tight.
- **A shortcut in the values remains,** strongest for affine laws. A better model might find more.
- **No conventional baseline searches clashing laws first,** so the conflict results do not show that Rhizome is needed for them.
- **No profile enlarges the hypothesis space.**
- The sandbox was exercised on one local kernel, plus the CI runners. Anything but x86_64 Linux is refused.
- The full risk list is in [DESIGN.md](DESIGN.md), and open decisions are in [REMEDIATION.md](REMEDIATION.md).
