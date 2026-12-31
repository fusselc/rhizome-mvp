# Verification record

Software verification only. Nothing here is evidence about reasoning ability, and no confirmatory experiment has been run.

## Revision

| Item | Value |
|---|---|
| Code verified | `111cc48a2af8d73dbe5458989d5f515c68ace50f` |
| Branch | `research/genesis-phase-zero` |
| Base | `main` at `ab503eb2fce7f776974b960b5fa43da4bad98c54`, which includes PRs #8 and #9 |
| Date | 30 December 2026 |

Later commits on the branch change only this file.

The first full run was on `a776b3c9dfa6d5d30d50af702b4cb74fe77d9460`. CI then failed there on both Python versions: one attack's unsandboxed control climbed seven folders, and the CI checkout is eight deep. `111cc48` changes that one line in `tests/test_isolation.py` and nothing else. The failure was reproduced at the same depth, then the Linux tests, breakage check and offline benchmark were rerun at that depth with the fix. The Windows run, the repeat benchmark, the 2% run and the private-world commands below are from `a776b3c`.

## Environment

| | Linux (full verification) | Windows (no sandbox) |
|---|---|---|
| System | Ubuntu 24.04.4 LTS under WSL2, kernel 6.18.58.1, x86_64 | Windows, x86_64 |
| Python | 3.12.3 | 3.14.11 |
| Packages | none beyond the standard library | none beyond the standard library |

CI repeats the Linux verification on Python 3.11 and 3.12. Its results are attached to the pull request.

## Commands and results

Run from `research/genesis/phase_zero`.

| Command | Result |
|---|---|
| `GENESIS_REQUIRE_ISOLATION=1 python3 -m unittest discover -s tests -t .` (Linux) | 75 run, 74 passed, 1 skipped (it covers platforms without the sandbox) |
| `python3 -m tests.mutants` (Linux) | all 16 deliberate breakages caught; 5 file and network attacks still blocked without the system-call filter; 1 control behaved as expected |
| `python -m unittest discover -s tests -t .` (Windows) | 75 run, 58 passed, 17 skipped |
| `unshare -rn python3 -m genesis.benchmark --dev-seed 1 ...` | exit 0, all answers valid |
| the same benchmark again, without `unshare` | `scores.json` identical byte for byte |
| README commands for a fresh private world, combined and in separate steps | exit 0 throughout; truth file mode 600 |

Of the 17 Windows skips, 16 need Linux. The other is the private-world test, skipped because that machine's temporary directory is inside a git worktree, where the generator refuses to write private worlds. It passes on Linux.

The private worlds above were throwaway. Their scores were discarded unread and the files deleted. No sealed dataset exists.

## Seeds

Only public dev seeds were used for development: 1 to 12 in tests, 1 for the benchmark.

| Dev seed 1, default allowance | SHA-256 |
|---|---|
| `packet.json` | `79d5fd93a41485bfe55746af2933dc6c1aeebb50d3a72334a5358265d9fe7975` |
| `truth.json` | `eca7281de182c46cd6a6963eb903e5ed702a8156ade9018e47127158c06f19ef` |
| `scores.json` | `e265f020861206ca1c9e8cb16ab706e1dae0be4ca09a4aa5fba9beb920bf6416` |
| code staged for investigators | `89e13a5712c14aa3ba1f6f12e4e3f52b9137939dd0bd9a63028a5a3a0faca6fc` |

## Budgets

Per system: 60 s CPU, 120 s wall time, 512 MiB memory, 4 MiB stdout, 64 KiB stderr, and 909,810 work units for dev seed 1 at 100 percent.

## Dev seed 1 output

These numbers show that the pipeline runs and that budgets bind when lowered. They must not be used to rank the systems.

| Allowance | System | Conflict F1 | Exact tracing | Rules | Work units | CPU |
|---|---|---|---|---|---|---|
| 100% | table | 1.000 | 1.000 | 1.000 | 16,595 | 164 ms |
| 100% | symbolic | 1.000 | 1.000 | 1.000 | 37,743 | 130 ms |
| 100% | graph | 1.000 | 1.000 | 1.000 | 28,701 | 241 ms |
| 100% | rhizome | 1.000 | 1.000 | 1.000 | 24,616 | 244 ms |
| 2% | table | 1.000 | 1.000 | 1.000 | 16,595 | 153 ms |
| 2% | symbolic | 1.000 | 1.000 | 0.500 | 18,196 | 101 ms |
| 2% | graph | 1.000 | 1.000 | 0.500 | 18,196 | 162 ms |
| 2% | rhizome | 0.800 | 1.000 | 0.750 | 18,196 | 199 ms |

At 2% the systems run out of work and leave laws unresolved, except the table, which finishes. Which laws are left depends mostly on search order, on one world with eight laws.

## Limitations

- At the default allowance all four systems tie at the ceiling, so the harness cannot yet separate them.
- Work units are self-reported and do not cost the same in every system.
- The sandbox was exercised on one local kernel, plus the CI runners. Other kernels and architectures are untested; anything but x86_64 Linux is refused.
- The generator, systems, oracle, scorer and tests share one author. Independent audit is still outstanding.
- The full risk list is in [DESIGN.md](DESIGN.md).
