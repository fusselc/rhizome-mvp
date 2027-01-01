# Independent challenger: can conventional methods explain Rhizome's gains?

Genesis Phase 1C. A competitor built from standard parts, compared with the historical systems of
Group A (`c72f98a`), Group B (`680bedd`) and the official baselines on the same public packets.

Start with **[REPORT.md](REPORT.md)**.

| File | What it is |
|---|---|
| [REPORT.md](REPORT.md) | Results, counterexamples, limits, recommendation |
| [REJECTION-CRITERIA.md](REJECTION-CRITERIA.md) | Standing rules: what evidence removes, replaces or keeps each mechanism |
| [PRIOR-ART.md](PRIOR-ART.md) | What is established, what is a combination, what may be open |
| [PREREGISTRATION.md](PREREGISTRATION.md) | Hypotheses and criteria, committed before any candidate code |
| [CALIBRATION.md](CALIBRATION.md) | Kernel selection and every scheduling variant tried |
| [READINGS.md](READINGS.md) | How open wordings in the plan were read, committed with the freeze |
| [DEVIATIONS.md](DEVIATIONS.md) | What changed after the freeze, including a correction that flips H3 against us |
| [results/tables.md](results/tables.md), [results/verdicts.json](results/verdicts.json) | Every number, generated |

## The competitor in one paragraph

Each record becomes a bitmap of the rules it contradicts. The state is the number of records each
rule misses, kept as bit slices, so adding a record is a ripple-carry addition over big integers
and withdrawing it is the same with borrows. Labels are AND and compare on those bitmaps. Claims
are traced with shared reachability sets. Under a record budget, a scheduler assumes the current
best rule is right, works out which records would settle each query, and reads the set that settles
most queries per record. Standard library only, no precompiled index.

## Order of commits

1. `2e2de62` prior art and preregistration, no candidate code
2. `21a831a` three kernels, selection and tuning on calibration seeds 3001–3010
3. `9b1653b` freeze: all code, analysis and readings. The 30 evaluation seeds are derived from
   this hash (`seeds.py`)
4. `da8e303` standing rejection criteria, before any evaluation result was opened
5. results, one correction (`DEVIATIONS.md`) and the report

## Run it

From `research/phase_one`, Python 3 standard library, Linux. The historical systems are read from
git, so the two historical commits must be in the clone.

```bash
git fetch origin c72f98a7b88eac50b9adf0c7bde9f282b73b36c9 680bedd22a393155c627179966e3e99e5a5e454b
```

Tests, about 50 seconds:

```bash
python3 -m unittest discover -s challenger/tests -t .
```

One part of the evaluation (`clash full warm warm_indexed stream footprint budget settle
allowance exact memory`), then the limitation cases, then the verdicts:

```bash
python3 -m challenger.evaluate budget --seeds challenger/results/seeds.json --out challenger/results
```

```bash
python3 -m challenger.limits --seeds challenger/results/seeds.json --out challenger/results/limits.json
```

```bash
python3 -m challenger.analyse challenger/results
```

Counts, coverage and labels reproduce exactly. Timings depend on the machine: compare ratios, and
run `clash`, `full`, `warm`, `warm_indexed`, `stream` and `limits` with nothing else running.

## Code map

`kernels/` the three candidates (`counts` won, `consensus`, `sql`) and the rule space ·
`solver.py` packet to answer · `schedule.py` reading order under a budget · `stream.py` adapter to
Group B's stream interface · `history.py` loads the historical code from its commits, unmodified ·
`staging.py` runs the competitor in the official sandbox · `cases.py`, `limits.py` controlled
limitation cases · `evaluate.py`, `analyse.py` evaluation and verdicts · `bakeoff.py` selection.

Nothing outside this directory was changed. No sealed world was generated and no language model was
evaluated.
