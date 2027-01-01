# Reproduce Astra

Use the root of this checkout. The investigator study uses the Python
standard library and the **unchanged** Phase Zero package. It was run on
x86-64 Linux with CPython 3.12.14. Python 3.11+ is required. The pilot and
its test additionally import Pydantic 2 and python-dotenv from the
[backend dependencies](../../backend/requirements.txt). They only create
an in-memory store. No model, network, Neo4j instance or new corpus is needed.

## Check the record locally

~~~sh
export PYTHONPATH=research/genesis/phase_zero
python3 -m unittest -v research.astra.test_astra
python3 -m research.astra.summarize | diff -u research/astra/results/SUMMARY.md -
python3 -m research.astra.ceiling | diff -u research/astra/results/ceiling.csv -
python3 -m research.astra.pilot
git diff --exit-code -- research/astra/pilot.csv
(cd research/genesis/phase_zero && python3 -m unittest tests.test_contract tests.test_oracle tests.test_scorer)
~~~

The summary checks the staged code digests, paired design, counts, packet
equality, limits and ablation work. It computes the gates with unrounded
fractions. The pilot command regenerates its small, deterministic CSV using
exact rational probabilities for the supplied decimal weights. The optional
chart command `python3 -m research.astra.figure` uses Matplotlib 3.10.8.

## Reconstruct an answer or rerun all systems

Use a machine supporting the [Phase Zero isolation requirements](../genesis/phase_zero/README.md#requirements).
The stock launcher needs user namespaces and a writable namespace setup
interface. Isolation failure stops the experiment. There is no unsandboxed
benchmark mode. In a restricted Cloud shell the outer sandbox made
`/proc/self/setgroups` read-only, so the run used the environment's approved
execution permission for the existing launcher. No host setting was changed.

~~~sh
export PYTHONPATH=research/genesis/phase_zero
python3 -m research.astra.replay 1 baseline 50 frontier
python3 -m research.astra.replay 1 inference-1 stock rhizome
~~~

Arguments are development seed, profile, cap and policy. Each replay
regenerates the public case and checks the original packet and truth. It
compares the trial packet hash, answer hash and reported metrics with the
CSV, then prints the complete answer and scorer diagnostics. These include
rule witnesses, source chains, rule judgments and detector metrics.

For the full study pick an output directory that does not yet exist.

~~~sh
export PYTHONPATH=research/genesis/phase_zero
python3 -m research.astra.study research/astra/reproduction
python3 -m research.astra.summarize --reproduction research/astra/reproduction
~~~

The second command requires identical non-resource fields for every row.
It recomputes the summary using the new timings and memory measurements.
Machine load can change the resource decision. The runner uses two
worker processes. Each runs one policy at a time in a fresh sandbox and
rotates the policy order with seed and profile. It performs 2,850 first runs
and 1,710 additional Astra replays. CPU is child user plus system time
including startup, rounded to milliseconds. Wall time includes sandbox
setup. RSS is the peak reported by the launcher. Simultaneous load and
interpreter differences matter. No cache is shared across policy runs.

## What the files contain

| Artifact | Interpretation |
| --- | --- |
| [results.csv](results/results.csv) | One row per condition and policy. The first four columns identify the row. Digests cover canonical input and output bytes. Counts are correct items and denominators, followed by charges and physical costs. |
| [run.json](results/run.json) | Platform, limits and code hashes of the two staged file sets. |
| [ceiling.csv](results/ceiling.csv) | The [secondary analysis](DIAGNOSTIC.md) recomputes exact per-law disagreement sets on the evaluator side for all 150 stress cases. The summary verifies the packet hashes and bound inequalities. |
| [SUMMARY.md](results/SUMMARY.md) | Coverage, resource distributions, paired differences, decision rules, profile and cap splits, status counts. |
| [pilot.csv](pilot.csv) | Exact endpoint probabilities and reported scores, mean steps, BFS feasibility, shortest distance and number of expanded nodes. Blank distance means unreachable within that radius. |

A cap of `stock` uses the profile exactly as generated. Numeric caps mean
a fraction of the number of records, **not** a fraction of the published
allowance. The runner checks the original packet/truth pair with
`check_truth`, then substitutes only the inference budget in a copy for a
stress case. The original semantic reference remains valid because admissible
rules, sources and labels are budget independent. The scorer checks work
against the trial packet. Its per-answer API permits this research comparison.
The official manifest and integrity checker would reject the modified packet
as a stock run. No altered truth or original manifest is written.

The six original systems get the original staging set. Astra systems receive
the public contract and solver only. Neither receives truth or the seed.
The scorer checks all emitted witnesses, labels, source sets and chains.
The study fails on a wrong resolved item, missing full-budget item, invalid
answer, work overrun or non-repeating Astra answer. Replays use independent
processes and the launcher's fixed hash seed. They test determinism in that
configuration. Charges remain self-reported. Tests independently count
Astra's group lookups and check interrupted traces.
