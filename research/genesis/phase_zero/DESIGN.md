# Design, assumptions and leakage risks

Written for whoever red-teams this harness. File references are relative to this directory.

## 1. What a world contains

- **Laws.** Eight per world. Each is one hidden rule from six published finite integer families (`genesis/contract/families.py`): affine, quadratic, modular, threshold, two-input affine, gated.
- **Records.** 18 per law, 144 in total, shuffled together. Each has inputs, a value and a stated tolerance of 0 or 1.
- **Claims.** 114 per world: 72 readings of single records and three further layers (24, 12, 6) that combine earlier claims with sum, difference, max or min. The 42 non-reading claims are all queried. `mentions` links are decoys that carry no evidence.

The hidden categories are clear, clear with faults, open, and open with a fault, two laws each. Which law has which category is private.

## 2. Keeping three kinds of trouble apart

| Kind | Definition | How it is guaranteed |
|---|---|---|
| Noise | gap from the true value is at most the stated tolerance | drawn from that range |
| Injected contradiction | gap of 4 to 11, always beyond tolerance | at most 2 per law, a published bound |
| Underdetermined law | two or more inequivalent rules fit the evidence | confirmed by the exhaustive oracle before the law is accepted |

A rule is **admissible** if at most two records of its law disagree with it. Every reference label follows from the set of admissible rules:

- Law: determined if all admissible rules agree on the whole domain, otherwise underdetermined.
- Record: contradictory if every admissible rule disagrees with it, consistent if none does, otherwise undetermined.
- Claim: tainted if every joint choice of admissible rules makes a source record false, sound if none does, otherwise indeterminate.

The reference is therefore what the evidence supports, not the hidden rule. An injected fault that nobody could identify is labelled undetermined, and calling it a contradiction is not rewarded.

## 3. Scoring

- **Rule recovery.** Rules are compared by their values over the whole domain, so equivalent forms score equally. An open law needs two admissible rules that really differ. A confident guess on an open law counts as an overclaim even if it matches the hidden rule.
- **Conflict detection.** Precision, recall and F1 on records labelled contradictory, plus how often noise is mistaken for contradiction.
- **Traceability.** The exact source set, with a valid step-by-step chain to each record.
- **Uncertainty.** `unresolved` is always allowed. It earns nothing and is reported separately from wrong answers.
- Metrics with nothing to measure are null, not 0 or 1. There is no composite score, because weighting one would be a research decision.
- Malformed, crashed or leaking output is scored as silence and marked invalid.

The evaluator recomputes the oracle and checks it against the truth file, the packet hash and the hidden faults before scoring anything.

## 4. The four systems

All four receive byte-identical packets and share the answer format, the final assembly step and the budget.

| System | Rule search | Source tracing |
|---|---|---|
| table | vote counting over the last parameter, grouped by the others | iterated joins |
| symbolic | interval propagation and splitting | Datalog-style fixpoint |
| graph | expansion from anchor records | shortest path, equal edges |
| rhizome | same code as graph, ordered by typed edge tension | cheapest path by edge tension |

Graph and Rhizome share one implementation (`graph_core.py`) and differ only in edge weights, so any difference between them comes from the weights. The weights are the prototype's `EDGE_TENSION_DEFAULTS` from `backend/app/models.py`, copied and not tuned.

"Rhizome" here means that edge-weighting mechanism applied to this task. It does not run the backend application. A reviewer should judge whether it represents Rhizome fairly before any comparison is taken seriously.

### Budgets

Every system gets the same limits: a work allowance stated in the packet, 60 s CPU, 120 s wall time, 512 MiB memory, 4 MiB of output and 64 KiB of stderr. The kernel or the runner enforces all but the work allowance, which each system counts for itself (risk R2).

## 5. Isolation

Each investigator runs in its own sandbox (`genesis/runner/launcher.py`):

- new user, mount, network, PID, IPC and UTS namespaces
- a fresh read-only root holding only the Python runtime, `contract/` and `investigators/`; the host filesystem is detached, and `/proc`, `/dev`, `/home` and `/tmp` are absent unless the Python runtime itself lives under one of them
- all capabilities dropped, `no_new_privs` set, and a system-call filter that refuses sockets, new processes, mounts, namespaces and tracing
- a fixed environment, no inherited file descriptors, and the packet on stdin as the only input besides the system's name

If any step fails, the investigator does not start. The sandbox attacks also run outside the sandbox as positive controls, so an attack that is simply broken cannot pass as a defence. `tests/mutants.py` removes layers one at a time and also checks that the file and network barriers hold without the system-call filter.

## 6. Assumptions

- **A1.** The rule families, their bounds and the two-fault limit are public. The task is inference in a known finite space, not open-ended discovery.
- **A2.** Laws are independent. No evidence about one law bears on another.
- **A3.** Tolerances are stated and true.
- **A4.** Claim values are always computed correctly. Contradictions exist only in records.
- **A5.** The host kernel, the Python runtime and whoever runs the generator are trusted.
- **A6.** Investigators are the four fixed programs in this repository. The sandbox is meant to stop mistakes and ordinary cheating, not an attacker with a kernel exploit.

## 7. Leakage and validity risks

### Threats to any future conclusion

- **R1. Ceiling effect.** All four systems reach the reference answer on dev seeds 1–6 at the default allowance, using roughly 2–6% of it. The harness cannot separate them at this difficulty. Difficulty and budget have to be fixed before the protocol is frozen, using dev seeds only.
- **R2. Work units are self-reported and not fully comparable.** One unit is one record checked against one rule, partial rule or box of rules, and those cost different amounts of real time. Only CPU, time, memory and output limits are enforced from outside. Do not rank systems by work units.
- **R3. Shared code.** All four systems share answer assembly, and all but symbolic share `solve_last`. A bug there would affect them together. The oracle shares no search code with them, but it does share `families.py`, which is checked against hand-computed values.
- **R4. One author.** The generator, systems, oracle and scorer were written together. Independent review is still needed.
- **R5. Few positives.** Worlds hold few certain contradictions (2–3 on dev seeds 1–6), so conflict F1 on one world moves in large steps.

### Ways information could leak

- **R6. Category structure is learnable.** Every world has exactly two laws of each category, and open laws use only 2–4 distinct inputs. A system that knows this could guess law status without reasoning. None of the four does. Varying the counts would remove the hint.
- **R7. Dev seeds are guessable.** Anyone can regenerate a dev world with its answers. That is intended, and it is why dev results show nothing about ability.
- **R8. Same user account.** The runner has no truth argument and never opens the truth file, but it runs as a user who could. The barrier is around the investigators, not the runner. For a sealed evaluation, keep the truth on another machine.
- **R9. The system-call filter is a deny list.** A dangerous call missing from it would be allowed, and a future kernel may add one. The namespaces and read-only root are the second barrier.
- **R10. Visible to investigators:** the clock, basic kernel details, the Python standard library, the system libraries, and each other's source. None of these holds world-specific information.
- **R11. Leak detection is literal.** The canary and seed are searched for as plain bytes, so an encoded copy would be missed. The sandbox is the defence; the canary is an alarm.
- **R12. Reports reveal answers.** `scores.json` contains a verdict for every law. Treat reports on private worlds as private.
- **R13. Contamination by reuse.** Nothing in the software stops someone from tuning on a private world after seeing its scores. That needs a process rule.

## 8. Suggested red-team targets

1. Read or infer the truth from inside the sandbox, including through timing or error messages.
2. Find a packet where the oracle and a hand analysis disagree.
3. Find a wrong answer that scores as correct, or a valid one that does not.
4. Predict law categories from the packet without fitting any rule.
5. Show that one baseline is weaker than a competent implementation would be.
6. Show that the shared graph core helps or hurts Rhizome relative to the ordinary graph beyond its weights.
