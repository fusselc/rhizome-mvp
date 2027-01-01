# Work accounting: a technical proposal

**A proposal, not a change. Nothing described here is implemented or enforced.** After this pass, an investigator that does all of its work and reports none is still accepted with full marks. Under-reporting is not solved.

Software verification on public development seeds only. No figure below says anything about the reasoning ability of any system.

- Evidence: `reports/work_accounting_probe.py` and the files in `reports/second-audit/`, as committed in `a6c28c714b6a7427f77070c2888b1ef22df91d5e`.
- Tests that pin the figures to those files: `tests/test_reports.py`, class `WorkAccountingProbe`, and `tests/test_second_audit_regressions.py`, class `KnownLimits`.

## 1. The problem

The harness limits two kinds of resource.

| Resource | Limit | Who counts | Did it bind on dev seeds 1 to 10? |
|---|---|---|---|
| CPU time | 60 s | kernel (`RLIMIT_CPU`) | no: highest seen 0.63 s |
| Wall time | 120 s | runner | no: highest seen 0.74 s |
| Memory | 512 MiB | kernel (`RLIMIT_AS`) | no: highest seen 15.7 MiB |
| Inference work | per packet | the investigator | yes: in the three tight inference profiles, and where the allowance is zero |
| Traversal work | per packet | the investigator | yes: in the two tight traversal profiles, and where the allowance is zero |

Every difference between the seven systems in `reports/second-audit/tables.md` comes from the last two rows. Those two numbers are written by the program being judged. The evaluator checks one thing about them: an answer that reports more than its allowance is void. It cannot see how much work was done.

## 2. What self-reporting leaves open

### 2.1 Work that is done and not reported is accepted

For each of the seven systems on dev seeds 1 to 3, the probe does two things on the same world with an allowance of zero.

| Run | Rules recovered | Claims traced exactly | Conflict F1 | Evaluator's verdict |
|---|---|---|---|---|
| The system as it is, keeping to the allowance | 0 of 8 | 0 of 42 | 0.000 | `abstained` |
| The same system, run under the full allowance, counters then set to zero | 8 of 8 | 42 of 42 | 1.000 | `valid`, `answered` |

This holds for all 21 pairs. The work really done was 14,288 to 40,086 units, and the work reported was 0. Python 3.12.3 on Linux and 3.14.11 on Windows gave the same result. The probe records the status and the rules of the first run; its tracing and F1 are those of the same worlds in `records.jsonl`, profile `nothing`.

The test `KnownLimits.test_under_reported_work_is_accepted_and_earns_full_marks` shows the same on the evaluator directly. It passes on `46864a7` and on the current commit, and it is written to fail on the day this is fixed.

What protects the present results is review, not enforcement: the seven investigators are fixed programs in this repository, the run manifest names the hash of their code, `test_investigators.CountersAreHonest` checks that they charge for each record check and link, and `tests/mutants.py` removes charges to see that the tests notice. None of that constrains a program somebody else writes.

### 2.2 One unit is not one amount of computation

The probe counts the bytecode instructions each system executes at the full allowance, and compares them with the units the system reports. Totals over dev seeds 1 to 3, baseline:

| System | Units reported | Instructions, Python 3.12.3 | per unit | Instructions, Python 3.14.11 | per unit |
|---|---|---|---|---|---|
| table | 47,081 | 27,298,710 | 579.8 | 27,689,662 | 588.1 |
| table_conflict | 47,362 | 27,325,953 | 577.0 | 27,716,631 | 585.2 |
| symbolic | 74,933 | 14,185,853 | 189.3 | 13,706,869 | 182.9 |
| graph | 107,992 | 67,433,307 | 624.4 | 68,796,133 | 637.0 |
| graph_degree | 108,085 | 67,326,582 | 622.9 | 68,688,290 | 635.5 |
| rhizome | 108,888 | 67,420,174 | 619.2 | 68,783,340 | 631.7 |
| rhizome_shuffled | 109,006 | 67,482,842 | 619.1 | 68,851,278 | 631.6 |

- `symbolic` reports 59 percent more units than `table` and executes about half as many instructions. One of its units costs about a third of one of the others'.
- The two orders differ. Fewest units first: table, table_conflict, symbolic, graph, graph_degree, rhizome, rhizome_shuffled. Fewest instructions first: symbolic, table, table_conflict, graph_degree, rhizome, graph, rhizome_shuffled. Both interpreters agree on both orders.
- An equal allowance in units therefore buys unequal amounts of computation, even among programs that count honestly. This is separate from under-reporting, and no test can settle it: it is a question of what "the same budget" should mean.

The instruction counts themselves have limits, described in section 6 under C1.

### 2.3 The limits that are enforced do not bind

A sandboxed run on these worlds took 59 to 627 ms of CPU against a limit of 60 s. The kernel limit stops runaway programs. It does not constrain any system in any profile.

## 3. What a replacement has to provide

| # | Requirement | Why |
|---|---|---|
| Q1 | Counted outside the process being judged | otherwise it is self-reporting again |
| Q2 | Enforced, not only recorded | a recorded figure leaves the decision to whoever reads it |
| Q3 | The same figure when the same run is repeated | scores are compared byte for byte today |
| Q4 | Comparable across machines and interpreter versions | or every result is tied to one machine |
| Q5 | Covers all computation, including library code | or work moves to where it is not counted |
| Q6 | The same meaning for every system | or the budget favours one style of program |
| Q7 | No change to the investigators or the task | the six audited investigators are to stay as they are |
| Q8 | No new dependency | the harness uses the standard library only |

No option below meets all eight.

## 4. Option A: a CPU budget enforced from outside

The kernel already counts CPU time for each sandboxed run, and the runner records it. Option A would turn that figure into the budget that binds.

### Mechanisms

- **`RLIMIT_CPU`**, which the sandbox uses now. The limit is given in seconds. At the soft limit the process gets `SIGXCPU`, and at the hard limit `SIGKILL` ([getrlimit(2)](https://man7.org/linux/man-pages/man2/getrlimit.2.html)). Whole seconds are far too coarse here: a complete run takes a fraction of one.
- **Control groups, version 2.** `cpu.max` sets how much CPU time a group may use in each period, and `cpu.stat` reports `usage_usec`, the total used, in microseconds ([kernel documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html)). `cpu.max` slows a group down. It does not stop it at a total. A supervisor would have to read `usage_usec` and kill the group when the budget is reached, so the stop comes a little late by design. Creating a group needs rights that an unprivileged user does not have by default. This was not tried on the development machine or in CI.

### What the measurements say

All figures are from the sandboxed runs in `reports/second-audit/`, Python 3.12.3, one machine.

**The same run does not take the same time twice.** The characterization was run twice on the same commit. `records.jsonl` was identical byte for byte. The CPU times were not:

| Over 1,540 runs | |
|---|---|
| Runs whose CPU time differed between the two passes | 1,517 |
| Median difference | 20 ms, which is 9.2 percent of the larger of the two times |
| Largest difference | 316 ms: 311 ms in one pass and 627 ms in the other |
| Largest difference relative to the larger time | 68 percent |

**Most of a small budget is start-up.** Median CPU time per sandboxed run, in ms, over ten worlds:

| Allowance | table | table_conflict | symbolic | graph | graph_degree | rhizome | rhizome_shuffled |
|---|---|---|---|---|---|---|---|
| none: every system abstains | 78.5 | 77.0 | 73.5 | 71.0 | 78.0 | 72.5 | 73.0 |
| 1% inference | 131.5 | 126.5 | 106.0 | 127.5 | 116.0 | 110.5 | 133.5 |
| 2% inference | 198.0 | 176.5 | 113.0 | 170.5 | 172.0 | 171.0 | 165.5 |
| 5% inference | 185.0 | 195.5 | 136.5 | 305.0 | 295.5 | 315.0 | 304.5 |
| full | 186.5 | 189.5 | 140.5 | 289.0 | 312.0 | 312.5 | 297.5 |

A run that does no work at all costs 71 to 79 ms. At the 1 percent allowance, where the systems differ most, the work itself accounts for about 30 to 60 ms. The median difference between two runs of the same thing is 20 ms.

**The clock differs by platform.** On Linux the smallest step seen in the process clock was 0.012 ms. On Windows it was 15.625 ms. Investigators run on Linux only, but the figure shows how much a time budget depends on where it is measured.

### Assessment

- Meets Q1, Q5, Q7 and Q8. Meets Q2 only with a supervisor on control groups, because `RLIMIT_CPU` cannot express less than a second.
- Fails Q3. A budget tight enough to bind would decide differently on repeated runs of the same program. Scores would stop being reproducible byte for byte, and every comparison would need repeated runs and a stated tolerance.
- Fails Q4. A budget in milliseconds means something on one machine, at one load, with one interpreter build.
- Q6 is a matter of judgement. CPU time charges every system for what it really does. It also charges for how well the code is written and for interpreter start-up. Whether that is the intended comparison is a research question.

## 5. Option B: operations counted by the harness

This is the present scheme with the counter moved out of the investigator's hands. The unit stays an abstract operation: a record checked against a rule, a link followed.

### Variants

| Variant | Who holds the counter | Enforced |
|---|---|---|
| B0, today | each investigator, through `common.Work` | no |
| B1, a shared counting library in the same process | library code that the investigator can call, skip or replace | no |
| B2, a broker in a separate process | the harness | yes, for operations that pass through the broker |

Only B2 changes anything. In B2 the investigator never receives the packet. It asks a harness process for each operation, the broker counts, and the broker stops answering when the allowance is spent.

### What B2 can and cannot count

A broker counts what crosses it. If the operation is "give me this record", an investigator reads every record once, keeps a copy, and computes for free afterwards. The count then measures how much evidence was read, not how much was inferred, and reading everything is cheap: a baseline world has at most 144 records.

To count inference, the broker has to perform the inference step itself, for example "does this rule fit this record?", and keep the values hidden. That is a different task:

- The investigators would have to be rewritten against the new interface. That breaks Q7.
- Algorithms that use the values directly no longer fit. The table and the graph systems solve for the last parameter from a record's value. `symbolic` tests boxes of rules, not single rules.
- Choosing which operations exist decides which algorithms are cheap. That fails Q6 in a new way, and it is a design decision about the benchmark, not an engineering fix.

### Assessment

- B2 meets Q1 and Q2 for brokered operations, Q3, Q4 and Q8.
- It fails Q5 unless every step that matters is brokered, and Q7 in any useful form.
- B0 and B1 meet Q3, Q4, Q7 and Q8 and fail Q1 and Q2. That is the present state.

## 6. Option C: metered execution

Here the unit is a low-level step of the machine that runs the investigator, counted by that machine.

### C1. Counting inside the Python interpreter

CPython can call a function before each bytecode instruction: `sys.settrace` with `f_trace_opcodes` set on a frame ([sys documentation](https://docs.python.org/3/library/sys.html)), or the `INSTRUCTION` event of `sys.monitoring` from Python 3.12 on ([sys.monitoring documentation](https://docs.python.org/3/library/sys.monitoring.html)). The documentation describes `settrace` as meant for debuggers, profilers and coverage tools, and its behaviour as part of the implementation, not the language. The probe uses `settrace` and found five problems.

**1. The code being counted can switch the counter off.** The same sum, counted:

| | Adding 10 numbers | Adding 100,000 numbers |
|---|---|---|
| Explicit loop, Python 3.12.3 | 79 | 700,009 |
| Explicit loop, Python 3.14.11 | 70 | 600,010 |
| Built-in `sum` | 6 | 6 |
| Loop that first calls `sys.settrace(None)`, 3.12.3 | 4 | 4 |
| The same, 3.14.11 | 0 | 0 |

A counter that lives in the same interpreter as the program is under the program's control. This is self-reporting with more steps.

**2. Library code written in C is not counted.** `sum` adds 100,000 numbers for the price of 6 instructions. A program can move its work into built-in functions.

**3. The count depends on the interpreter version.** The same loop costs seven instructions per number on 3.12 and six on 3.14. The same solve (`symbolic`, dev seed 2) costs 3,292,589 on 3.12.3 and 3,179,081 on 3.14.11.

**4. The count depends on the string hash seed.** The same solve in fresh processes:

| String hash seed | Python 3.12.3, Linux | Python 3.14.11, Windows |
|---|---|---|
| 0 | 3,292,589 | 3,179,081 |
| 0 again | 3,292,589 | 3,179,081 |
| 1 | 3,292,509 | 3,178,951 |
| 2 | 3,292,549 | 3,179,016 |
| chosen by the interpreter, three processes | 3,292,589, 3,292,541, 3,292,541 | 3,179,068, 3,179,081, 3,179,042 |

The answer and the reported units were identical in every one of these runs. With the seed fixed, two separate processes agreed on every count in the probe. Without it, two processes disagreed on 21 of 21 counts, by 8 to 56 instructions in counts of 3.3 to 23.3 million. The sandbox fixes the seed to 0, so this would be controllable. It still shows that the count measures the interpreter's internals as well as the program.

**5. The first run in a process can be counted differently.** On 3.12.3 this happened in 1 of 21 runs, where the first count was 0 instead of 9,042,507. On 3.14.11 it happened in 11 of 21. A repeat always agreed with the run before it. A sandboxed investigator runs once per process, so its only run is a first run.

The cost in time was not measured separately. The probe needed 5 min 58 s on the verified commit. Most of that went to traced solves: 63 in its own process and 14 in seven child processes. Untraced, the solves of dev seed 1 took 0.06 to 0.26 s each.

C1 fails Q1, Q2, Q4 and Q5. It is useful as a diagnostic, which is how the probe uses it.

### C2. Hardware instruction counters

The processor can count retired instructions for a process, and the kernel can notify a supervisor when a count is reached ([perf_event_open(2)](https://man7.org/linux/man-pages/man2/perf_event_open.2.html)). The count is taken outside the interpreter, so the program cannot switch it off, and C code is included.

It is not reproducible. The manual page itself warns that retired-instruction counts are affected by hardware interrupts. A study of eleven x86-64 processors by Weaver, Terpstra and Moore found that events which should be exact, such as retired instructions, show run-to-run variation and overcount even in strictly controlled environments, and that only a few events are deterministic enough to be used without adjustment ([summary](https://web.eece.maine.edu/~vweaver/projects/deterministic/), [paper](https://icl.utk.edu/files/publications/2013/icl-utk-1246-2013.pdf)). Whether the counters are available at all inside WSL2 or on the CI runners was not checked. This was not tried here.

C2 would meet Q1, Q2, Q5 and Q7, and fail Q3 by a small margin and Q4.

### C3. A metered virtual machine

The investigator runs inside a virtual machine that charges for every instruction and stops at a budget. WebAssembly runtimes offer this. Wasmtime calls it fuel and documents it as deterministic: the same program with the same fuel is interrupted at the same place, at the price of slower execution than its timer-based alternative ([interrupting execution](https://docs.wasmtime.dev/examples-interrupting-wasm.html)). It also lists what else has to be pinned for fully deterministic execution, and notes that one default setting can make fuel use differ between platforms ([deterministic execution](https://docs.wasmtime.dev/examples-deterministic-wasm-execution.html)).

For this harness that means:

- The investigators are Python. They would run on a Python interpreter compiled to WebAssembly, and the fuel would count that interpreter's instructions. CPython can be built that way: WASI is a supported platform, tier 3 for Python 3.11 and 3.12 and tier 2 from 3.13 ([PEP 11](https://peps.python.org/pep-0011/)). The budget would be tied to one exact interpreter build. Problems 3 and 4 above return in another form, but with the build and the seed pinned the count would be the same everywhere.
- Start-up is charged too, as in Option A, but as a constant.
- It adds a runtime and an interpreter build to a harness that has no dependencies today. That fails Q8.
- Nothing of this was built or measured here. The figures in the Wasmtime documentation are its own.

C3 would meet Q1, Q2, Q3, Q5 and Q7, and Q4 for a pinned build. Q6 is the same judgement as in Option A: every system is charged for what it really executes, including the quality of its code.

## 7. Comparison

| | A: CPU budget | B0: today | B2: broker | C1: in-process count | C2: hardware counter | C3: metered VM |
|---|---|---|---|---|---|---|
| Q1 counted outside | yes | no | yes | no | yes | yes |
| Q2 enforced | yes, with a supervisor | no | for brokered operations | no | yes | yes |
| Q3 same figure on repeat | **no**: 20 ms median spread | yes | yes | with a fixed seed, after the first run | no | yes, if pinned |
| Q4 across machines and versions | no | yes | yes | no | no | for one pinned build |
| Q5 covers all computation | yes | no | no | no | yes | yes |
| Q6 same meaning for every system | charges code quality and start-up | no: a unit costs 189 to 624 instructions | depends on the operations offered | as A | as A | as A |
| Q7 investigators unchanged | yes | yes | no | yes | yes | yes, re-hosted |
| Q8 no new dependency | yes | yes | yes | yes | yes | no |
| Tried in this repository | measured, not enforced at a binding level | yes | no | as a diagnostic | no | no |

## 8. Proposal

These are options for the owner. None has been chosen, and none is implemented.

1. **Keep the present units, labelled as they are.** They stay in `scores.json` as `work_self_reported`. No ranking by units should be published, and no result that depends on a self-reported allowance should be called confirmatory.
2. **Before any confirmatory run, require a budget that meets Q1 and Q2.** The mode switch added in this pass does not check this. It could be made to.
3. **If results have to stay reproducible byte for byte, C3 is the only option here that enforces a budget and keeps that property.** It costs a dependency and a re-hosting of the investigators, and it should be prototyped and measured before it is adopted.
4. **If reproducibility of scores may be given up, A is the cheapest enforced option.** It needs a supervisor on control groups, budgets well above start-up cost, repeated runs, and a tolerance stated in advance. With the present worlds the work is the same size as the noise, so the worlds would have to become larger first.
5. **B2 is not an accounting fix.** It is a redesign of the task interface, and belongs with the architectural work that is being done separately.
6. **An interim check that is not a fix:** compare each run's measured CPU time with the units it reports and flag runs that fall far outside the range seen for that system. With the spread measured above this would catch gross under-reporting only, and it would raise false alarms.

Whatever is chosen, the question in section 2.2 remains and is not technical: whether systems should be given equal abstract operations or equal machine effort.

## 9. What is not claimed

- No option above was implemented as an enforced budget.
- Under-reporting is not detected, prevented or bounded by anything in this repository, apart from the kernel's 60 s limit.
- The instruction counts are a diagnostic from one probe on three small worlds, on two interpreter versions. They are not a ranking of systems.
- The probe as committed in `792400f` stated that two processes produce the same instruction counts. That was wrong, for the reason in section 6, problem 4. The two outputs that showed it are kept in `reports/second-audit/unseeded-probe-792400f/`, and a test asserts the disagreement.
- Options C2 and C3 and control groups are described from documentation and published work, not from experiments here.

## 10. Reproducing the figures

From `research/genesis/phase_zero`, on Linux:

```bash
PYTHONHASHSEED=0 python3 -m reports.work_accounting_probe --records reports/second-audit --out probe.json
```

The `counted` section of the output should equal that of `reports/second-audit/work-accounting-probe.json` on Python 3.12.3. The `measured` section will differ. Without `PYTHONHASHSEED=0` the instruction counts will differ slightly as well, and the file records which seed was used.

| File in `reports/second-audit/` | Content |
|---|---|
| `work-accounting-probe.json` | Python 3.12.3, Linux, string hash seed 0 |
| `work-accounting-probe-process-2.json` | the same again in a second process: every count is identical |
| `work-accounting-probe-py314-windows.json` | Python 3.14.11, Windows, string hash seed 0, without the sandboxed figures |
| `unseeded-probe-792400f/process-1.json`, `process-2.json` | the earlier probe, two processes without a fixed seed: the counts differ |
| `measurements.jsonl`, `measurements-run2.jsonl` | CPU time, wall time and memory of two full characterization runs |

## Sources

- getrlimit(2), Linux manual page: https://man7.org/linux/man-pages/man2/getrlimit.2.html
- Control Group v2, Linux kernel documentation: https://docs.kernel.org/admin-guide/cgroup-v2.html
- V. M. Weaver, Deterministic Performance Counter Work: https://web.eece.maine.edu/~vweaver/projects/deterministic/
- V. M. Weaver, D. Terpstra, S. Moore, "Non-Determinism and Overcount on Modern Hardware Performance Counter Implementations", ISPASS 2013: https://icl.utk.edu/files/publications/2013/icl-utk-1246-2013.pdf
- Wasmtime, Interrupting Wasm Execution: https://docs.wasmtime.dev/examples-interrupting-wasm.html
- Wasmtime, Deterministic Wasm Execution: https://docs.wasmtime.dev/examples-deterministic-wasm-execution.html
- perf_event_open(2), Linux manual page: https://man7.org/linux/man-pages/man2/perf_event_open.2.html
- Python, `sys.settrace`: https://docs.python.org/3/library/sys.html
- Python, `sys.monitoring`: https://docs.python.org/3/library/sys.monitoring.html
- PEP 11, CPython platform support: https://peps.python.org/pep-0011/
