# Genesis Phase Zero harness

Experimental machinery for Genesis: a world generator, seven investigators and a scorer. It uses no LLM, no network, no GPU and no packages beyond the Python standard library.

**Everything produced here is software verification. No result from this directory is evidence that any system reasons better than another.** The sealed evaluation dataset does not exist and must not be generated until the protocol is approved.

- [DESIGN.md](DESIGN.md): design choices, assumptions and leakage risks, written for a red-team reviewer
- [REMEDIATION.md](REMEDIATION.md): each finding of the audits of `01173ca` and `46864a7`, its cause, fix, test and remaining risk
- [SECOND-AUDIT-VERIFICATION.md](SECOND-AUDIT-VERIFICATION.md): the current record: commits, commands, hashes, results, failures and limitations
- [WORK-ACCOUNTING-PROPOSAL.md](WORK-ACCOUNTING-PROPOSAL.md): three ways to measure work from outside, compared. None is implemented.
- [PUBLIC-DEV-VERIFICATION.md](PUBLIC-DEV-VERIFICATION.md): the record of the first remediation, kept unchanged. It describes `7713708`, with six investigators.
- [VERIFICATION.md](VERIFICATION.md): the original record, kept unchanged. It describes the version before the first audit.

## How it fits together

```
generator ──> packet.json ──> runner ──> sandbox (one investigator each) ──> answers + run.json
    │                                                                              │
    └───────> truth.json ─────────────────────────────────────────────────> evaluator
```

| Process | Reads | Writes |
|---|---|---|
| `genesis.generator` | a seed | public `packet.json`, private `truth.json` |
| `genesis.runner` | the packet only; it has no truth argument | one raw answer per system, `run.json` |
| investigator (one sandbox each) | packet bytes on stdin | answer bytes on stdout |
| `genesis.evaluator` | packet, truth, answers | `scores.json`, `runtime.json` |

The investigators are `table`, `table_conflict`, `symbolic`, `graph`, `graph_degree`, `rhizome` and `rhizome_shuffled`. A run counts only if it holds exactly these seven. `table_conflict` was added after the second audit; the other six are unchanged.

Before it scores anything, the evaluator rebuilds the world from the seed and settings in the truth file and refuses files that differ by a byte.

## Requirements

- Python 3.11 or newer.
- Generating and scoring work on any platform.
- Running investigators needs x86_64 Linux with unprivileged user namespaces. The runner refuses to start without them; there is no unsandboxed mode.
- On Windows, use WSL2. From PowerShell in the repository root:

  ```powershell
  wsl -d Ubuntu --cd "$PWD\research\genesis\phase_zero"
  ```

- Ubuntu 24.04 outside WSL blocks unprivileged user namespaces by default. To allow them until the next reboot: `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`. This relaxes a host-wide protection, so use a disposable machine if that matters to you.

Run every command below from `research/genesis/phase_zero` in a Linux shell.

## Test

```bash
GENESIS_REQUIRE_ISOLATION=1 python3 -m unittest discover -s tests -t .
python3 -m tests.mutants
```

The first command runs the unit, integration and sandbox-attack tests. The variable makes missing isolation a failure instead of a skip. The second breaks the harness in 57 ways, one at a time, and checks that the tests notice. Together they took about 17 minutes on the development machine.

## Benchmark on the public dev seed

```bash
out=$(mktemp -d)
python3 -m genesis.benchmark --dev-seed 1 --out "$out/run" --private-dir "$out/private"
```

## Shortcut controls and difficulty

```bash
python3 -m genesis.controls --out controls.json      # can labels be guessed without fitting a rule?
python3 -m genesis.characterize --out difficulty     # every profile, dev seeds 1 to 10, every system
python3 -m reports.posthoc_probe --out probe.json    # stronger shortcut check, added after the first results
```

The characterization writes four files:

| File | Content |
|---|---|
| `records.jsonl` | one line per world, with every system's scores, outcome, limits, settings and hashes; reproducible byte for byte |
| `measurements.jsonl` | time and memory of every run; differs from run to run |
| `results.json`, `tables.md` | totals, computed from `records.jsonl` and nothing else |

```bash
python3 -m genesis.characterize --verify difficulty                               # do the totals follow from the records?
python3 -m genesis.characterize --rebuild difficulty/records.jsonl --out rebuilt  # the totals again, from the records alone
PYTHONHASHSEED=0 python3 -m reports.work_accounting_probe --records difficulty --out work.json   # what self-reported work leaves open
```

The probe counts bytecode instructions, and those counts depend on the string hash seed and on the Python version. `PYTHONHASHSEED=0` is the seed the sandbox uses.

Results are in `reports/`. The files at its top level belong to the first remediation and are unchanged. Those of the second audit pass are in `reports/second-audit/`.

## Benchmark on a fresh private world, offline

```bash
umask 077
base="$HOME/genesis-worlds/$(date -u +%Y%m%dT%H%M%SZ)"
unshare -rn python3 -m genesis.benchmark --private --out "$base/run" --private-dir "$base/private"
```

`unshare -rn` runs all three processes in a namespace with no network. The seed is 256 bits from the operating system and is stored only in `truth.json`; it is never printed. The generator refuses to write a private world anywhere inside a git worktree, including when a parent folder such as your home directory is itself a repository. On WSL, keep private worlds on the Linux filesystem as above, because file permissions are not reliably enforced under `/mnt`.

A world stops being unseen once anyone has looked at its truth file or scores. Do not tune a system and then report results on the same world.

### The same thing in separate steps

Use this to generate on one machine, run on another and score on a third. Set `base` to a new directory first; existing worlds are never overwritten.

```bash
unshare -rn python3 -m genesis.generator --private --public-dir "$base/public" --private-dir "$base/private"
unshare -rn python3 -m genesis.runner --packet "$base/public/packet.json" --answers-dir "$base/answers"
unshare -rn python3 -m genesis.evaluator --packet "$base/public/packet.json" --truth "$base/private/truth.json" \
  --truth-sha256 "$committed_hash" --answers-dir "$base/answers" --report-dir "$base/report"
```

Only `packet.json` needs to reach the machine that runs the investigators. The generator prints the SHA-256 of both files. Publish or store the truth hash elsewhere before the run, then pass it as `committed_hash`. That commits to the answers without revealing them. Rebuilding the world from its seed catches an edited truth file, but only the hash shows that the seed and settings were fixed beforehand. The scores state whether a hash was checked.

### Development and confirmatory mode

The evaluator runs in `--mode development` unless told otherwise. `--mode confirmatory` is refused unless `--truth-sha256` is given and matches, `--commitment-ref` says where that hash was kept, and the seed is not a public development seed:

```bash
unshare -rn python3 -m genesis.evaluator --mode confirmatory --truth-sha256 "$committed_hash" \
  --commitment-ref "where the hash was published before the run" \
  --packet "$base/public/packet.json" --truth "$base/private/truth.json" --answers-dir "$base/answers" --report-dir "$base/report"
```

The note is recorded as given. The program cannot check who held the hash or when it was stored, so the mode is a label that the process around it has to earn. No confirmatory run has been made, and none should be until the protocol is approved.

### Rebuild a private world from its seed

Save the 64 hex digits that follow `private:` in the truth file's `seed` field, then:

```bash
python3 -m genesis.generator --seed-file seed.txt --public-dir "$new/public" --private-dir "$new/private"
```

## Options and exit codes

`--profile NAME` selects a difficulty profile from `genesis/private/config.py`. The default is `baseline`. It replaces the earlier `--work-percent`.

| Code | Meaning |
|---|---|
| 0 | finished, every answer valid |
| 1 | finished, at least one answer was invalid and scored as silence |
| 2 | bad arguments, or a refusal: a file, the settings, the rebuilt world, the commitment or the run manifest failed a check, or the evaluator met an error it did not foresee. No report is written. |
| 3 | the sandbox could not be established, so nothing was run |

## Adding a system

Add a module with `solve(packet) -> answer` in `genesis/investigators/`, register it in that package's `__main__.py` and in `SYSTEMS` in `genesis/contract/packet.py`. Add it to `SYSTEMS` in `tests/support.py` as well. Charge every record check to `inference` and every link followed to `traversal`. Registering a system changes the hash of the staged code, so earlier run manifests no longer match this checkout. The format is defined by `genesis/contract/answer.py`, and the full task statement is `TASK` in `genesis/contract/packet.py`.
