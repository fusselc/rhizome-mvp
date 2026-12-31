# Genesis Phase Zero harness

Experimental machinery for Genesis: a world generator, six investigators and a scorer. It uses no LLM, no network, no GPU and no packages beyond the Python standard library.

**Everything produced here is software verification. No result from this directory is evidence that any system reasons better than another.** The sealed evaluation dataset does not exist and must not be generated until the protocol is approved.

- [DESIGN.md](DESIGN.md): design choices, assumptions and leakage risks, written for a red-team reviewer
- [REMEDIATION.md](REMEDIATION.md): each finding of the audit of `01173ca`, its cause, fix, test and remaining risk
- [PUBLIC-DEV-VERIFICATION.md](PUBLIC-DEV-VERIFICATION.md): current commit, commands, hashes, results and limitations
- [VERIFICATION.md](VERIFICATION.md): the original record, kept unchanged. It describes the version before the audit.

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

The investigators are `table`, `symbolic`, `graph`, `graph_degree`, `rhizome` and `rhizome_shuffled`. A run counts only if it holds exactly these six.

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

The first command runs the unit, integration and sandbox-attack tests. The variable makes missing isolation a failure instead of a skip. The second breaks the harness in 29 ways, one at a time, and checks that the tests notice.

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

Results from the verified commit are in `reports/`.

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

Only `packet.json` needs to reach the machine that runs the investigators. The generator prints the SHA-256 of both files. Publish or store the truth hash elsewhere before the run, then pass it as `committed_hash`. That commits to the answers without revealing them, and it is the only protection against a carefully edited truth file. The scores state whether a hash was checked.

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
| 2 | bad arguments, or a file or the run manifest failed an integrity check |
| 3 | the sandbox could not be established, so nothing was run |

## Adding a system

Add a module with `solve(packet) -> answer` in `genesis/investigators/`, register it in that package's `__main__.py` and in `SYSTEMS` in `genesis/contract/packet.py`. Charge every record check to `inference` and every link followed to `traversal`. The format is defined by `genesis/contract/answer.py`, and the full task statement is `TASK` in `genesis/contract/packet.py`.
