# Reproducing the public development study

Run from the **repository root** on Linux with CPython 3.11 or later. Standard library only. The reported run used CPython 3.12.14 on Linux 6.18.64 x86-64 with a two-CPU quota. No network, inference service or model weights are needed. Every generation command below uses public development data. None registers the candidate in Genesis.

## Revisions

| Item | Commit |
|---|---|
| Genesis starting tree | `28dffad21c1a127e423f8d5a1c40e4b9485244b5` |
| [Astra study](https://github.com/fusselc/rhizome-mvp/tree/c72f98a7b88eac50b9adf0c7bde9f282b73b36c9/research/astra) | `c72f98a7b88eac50b9adf0c7bde9f282b73b36c9` |
| [Opus study](https://github.com/fusselc/rhizome-mvp/tree/680bedd22a393155c627179966e3e99e5a5e454b/research/architecture/group_b) | `680bedd22a393155c627179966e3e99e5a5e454b` |
| [Development preregistration](PREREGISTRATION.md) | `137e27024ee6bad25f56a94fdc6a47fa1c71c7bd` |
| Solver, evaluator, tests, analysis and runner freeze | `8821bbb00c0d2fbafe5c1c5703ebd8efcf2956ef` |

Both new commits were pushed before their respective next stages. The study branches supply background only. They need no checkout or imports. The extra staging and regression checks in `test_delivery.py` follow the code freeze and do not enter the experiment.

## Quick checks

```sh
export PYTHONPATH=research/genesis/phase_zero:research/phase_one
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
study=research/phase_one/synthesis
python3 -m unittest discover -s "$study" -t research/phase_one -v
```

The following comparison uses the small three-reading fixture. The query requires two conflicting readings. With two paid checks, 000 abstains while 010, 100 and 111 prove taint. In a real invocation supply the same public packet format on standard input.

```sh
python3 - <<'PY'
from synthesis.test_engine import joint
from synthesis.engine import Session
for policy in ("000", "010", "100", "111"):
    report = Session(joint(2), policy, public=True).run()
    print(policy, report.answer["claims"]["C004"]["status"], report.answer["work"])
PY
python3 -c 'from synthesis.test_engine import joint; from genesis.contract.codec import dumps; import sys; sys.stdout.buffer.write(dumps(joint(2)))' | python3 -m synthesis.adapter 111
```

To follow a conclusion through revisions, use the separate scenario interface. This prints a conditional sound judgment, abstention on an infeasible law, recovery on correction, suspension on loss of a cited source, and recovery on reinstatement. Removing the extra copy leaves the original evidence.

```sh
python3 - <<'PY'
from synthesis.test_stream import fixture
from synthesis.stream import events
from synthesis.engine import Session
packet = fixture()
session = Session(packet, "111", scenario=packet["task"]["max_faults_per_law"])
for kind, rows in events(packet):
    report = session.run(rows)
    note = report.explain("C003")
    print(kind, note["kind"], note["conclusion"],
          report.answer["work"]["inference"], len(report.withdrawn))
PY
```

## Rebuild and verify the reported tables

Keep the exports above. The manifest verifies the recorded files against this checkout. The analysis checks for paired inputs, repeated or missing keys, complete policy panels, and complete edit cycles. Rebuilding from saved measurements exercises the analysis without timing any solver.

```sh
(cd "$study/results" && sha256sum -c SHA256SUMS)
python3 - <<'PY'
from pathlib import Path
from synthesis.analysis import report
folder = Path("research/phase_one/synthesis/results")
if report(folder).encode() != (folder / "tables.md").read_bytes():
    raise SystemExit("tables differ")
print("Recorded tables reproduced")
PY
```

## Run the frozen panel again

Use a fresh output directory. The static runner creates it. The revision runner adds separate files without overwriting any existing run. Both use a fixed hash seed for child processes. The default panel is dev seeds 31 through 40. For a shorter software check append `--seeds 1` to all three Python commands and omit the file comparisons.

```sh
out="$(mktemp -d)/panel"
python3 -m synthesis.study "$out"
python3 -m synthesis.revisions "$out"
python3 -m synthesis.analysis "$out"
cmp "$study/results/records.jsonl" "$out/records.jsonl"
cmp "$study/results/stream.jsonl" "$out/stream.jsonl"
```

The deterministic records should agree byte for byte. Wall time, CPU, peak memory and table entries derived from them can differ. The analysis never uses elapsed time to assign checks. Expect several minutes for cold processes and world generation.

## What is measured

* [Static records](results/records.jsonl) contain packet and answer digests, profile, seed, cap, policy, work, limits, counts and replay flags. Cap 0 denotes a stock case, including the stock profile named `nothing`. A positive cap is a percentage of one record pass. Each original pair is generated with a public seed and validated with `check_truth`. A stress copy changes only the inference allowance. The original semantic reference is valid because budgets do not alter admissibility. Scoring uses Genesis's per-answer API plus a per-query joint check of status, source set and chain validity. This bypasses official manifest acceptance and independent regeneration.
* [Static measurements](results/measurements.jsonl) pair on seed, profile, cap and policy. A new Python process handles each trial. Two workers run concurrently with rotating launch order. CPU is the child process clock through output flush, excluding final telemetry and shutdown. Wall time covers the subprocess call. Solve time includes validation, index construction, preprocessing and decisions. The common worker imports the synthesis engine for all policies. Conventional modules are imported on their own runs inside the solve interval. Their separate preparation phases are uninstrumented. Setup measures index construction. Preprocessing measures live indexing, tracing, conflicts and snapshot reconciliation. These are nested timings. Adding them to solve time double counts work.
* [Stream records](results/stream.jsonl) and [stream measurements](results/stream_measurements.jsonl) pair on seed, cap, step and policy. Step 0 starts with the complete record list, subject to the assigned cap from the outset. The cap resets each snapshot. The worker starts fresh per policy, seed and cap, and reuses the domain index. CPU and wall time cover the decision update and withdrawal bookkeeping, excluding snapshot parsing, output serialization and evaluator work. Initialization includes index construction. Stream RSS is cumulative peak so far. Linux peak RSS uses `VmHWM` from the worker's own process, in KiB. The fallback is `getrusage`, whose units and inheritance behavior vary by platform.
* [Revision reference](stream.py) enumerates admissible rules independently of the bitmap solver. It recalculates every changed law from scratch, reuses reference results for exactly unchanged laws, and reevaluates the entire query set. Unresolved items are counted as missing only when eligible. The withdrawal check compares semantic verdict changes, including a changed determined function. The recorded trial digest covers the live snapshot and limits. Reconstruct the fixed DAG from the baseline at the same public seed.
* [Tables](results/tables.md) include all cells, per-cap and profile coverage, abstentions, timings, memory, predictions, intervals and thresholds. The bootstrap samples paired seed clusters. A case-level win and a seed-level win answer different questions. The intervals describe sensitivity to these ten seeds and omit measurement uncertainty within a seed.

## Limits of the verification

The investigator code uses public contract imports and receives no truth, hidden rule, profile or seed argument. The revision worker reads snapshots in order from one pipe. The parent submits the full sequence, so the protocol relies on the implementation reading one line at a time. Separate processes and the staging test check the data path. They do not enforce filesystem, network, or future-event isolation. Static workers have a timeout. Computation is self-reported and timings are exploratory. The manifest lives in the same repository as the results, with no independent custodian.

## Replay the reported failure

This diagnostic was selected after measurement. Reconstruct the two policies on the same stress packet, compare their digests, then list the paid records and the changed query statuses.

```sh
python3 - <<'PY'
from pathlib import Path
from genesis.contract.codec import dumps, loads, sha256
from synthesis.engine import Session
from synthesis.study import world

p, _ = world(39, "faults-max")
p["limits"]["inference"] = len(p["records"]) // 4
records = Path("research/phase_one/synthesis/results/records.jsonl")
runs = []
for policy in ("100", "110"):
    report = Session(p, policy, public=True).run()
    row = next(r for r in map(loads, records.read_bytes().splitlines())
               if (r["seed"], r["profile"], r["cap"], r["policy"]) == (39, "faults-max", 25, policy))
    if sha256(dumps(report.answer)) != row["answer_hash"]:
        raise SystemExit("replay differs")
    print(policy, row["q"], {law: sorted(s.counts.cells) for law, s in report.states.items()})
    runs.append(report)
for q in p["queries"]:
    tags = [r.answer["claims"][q]["status"] for r in runs]
    if tags[0] != tags[1]:
        print(q, tags, runs[0].groups[q])
PY
```
