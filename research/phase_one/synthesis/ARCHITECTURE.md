# Specification of the Phase 1B investigator

The investigator answers a finite question. For each law it considers every distinct function in the published families of that arity. It checks whether a claim's **source records can all agree at once**. Accidental cancellation in the numerical value of a claim cannot rescue unreliable sources.

## Boundaries

```text
                    Public packet or live snapshot
                       /                     \
        derived_from paths                 allowed functions
                 |                                 |
          source sets                    prediction index
                 |                                 |
         query dependencies ----next check----> agreement masks
                 |                                 |
                 |                       disagreement counts <--- C undo
                 |                                 |
                 |                  B clashes ---> possible and guaranteed sets
                 |                                 |
                 +---------- joint proofs <--------+
                                  |
                   A redirects work while open
                                  |
                answer and separate inspection report
```

[space.py](space.py) implements a representation. [reasoning.py](reasoning.py) implements proof rules and tracing. [engine.py](engine.py) assembles the policies and runs snapshots. [adapter.py](adapter.py) is the only public wire entry point. Generation, reference answers, scoring and experimental conditions live outside that entry point.

The index is a table. The graph describes dependencies. An edge does not get a credibility weight. The same inference semantics could use sets of canonical tuples instead of integer masks. Changing representation would change physical costs and could change the meaning of an inference charge.

## Factorial design

| ABC | Check allocation and ordinary verdicts | Extra logical constraints | State across snapshots |
|---|---|---|---|
| 000 | Fixed plan, finished laws | None | Rebuild |
| 100 | Frontier, partial proofs | None | Rebuild |
| 010 | Fixed plan, finished laws | Conflict pairs | Rebuild |
| 001 | Fixed plan, finished laws | None | Ledger |
| 110 | Frontier, partial proofs | Conflict pairs | Rebuild |
| 101 | Frontier, partial proofs | None | Ledger |
| 011 | Fixed plan, finished laws | Conflict pairs | Ledger |
| 111 | Frontier, partial proofs | Conflict pairs | Ledger |

Every factorial and matched policy traces from each query in ID order by breadth-first search. It charges every followed `derived_from` edge, even on revisits. It retains the first chain to each source and ignores `mentions`. Tracing has priority over pair comparisons. An interrupted trace or a missing required leaf yields an empty path map and an unresolved status for that query. A completed trace can be returned on an unresolved query. Paths certify source membership. The admissibility proof can also depend on observations of the same laws outside those paths.

All factorial and matched policies have the same index, within-snapshot counts, exact semantics on finished laws, deterministic tie breaking, residual spending and limits. The diagnostic API can inspect the count partition and bounds even when A is off. Only the enabled proof rules influence verdicts and check selection.

* **A off.** Among affordable subsets of laws maximize the number of completely covered queries. Break ties by more query-law incidences, then lower cost, then lexical order. Visit chosen and then unchosen laws by cost and ID. Within each law prefer records belonging to more traced queries, then lower ID. For more than 12 laws the implementation falls back to cheapest first to bound planning cost. Genesis has eight. In the factorial, incomplete laws supply no ordinary labels. B can still prove joint taint from a pair.
* **A on.** Each unresolved query splits one vote across its pending laws. Select the largest vote total per remaining check, then cheaper law, then ID. Check the most demanded unread record of that law, ties by ID. Update affected local labels. A settled taint can retire the query once all touched laws have an existence guarantee. Idle capacity finishes cheaper laws. This heuristic has no optimality or probability interpretation.
* **B off.** No pair scan, reserved loss or direct pair proof. Two independently checked sources can still be found incompatible by ordinary joint inference. Suppressing that result would change the task.
* **B on.** Compare same-site intervals, charge every comparison and use the logical implications below. This leaves the fixed plan unchanged. With A, early proofs can change the order of subsequent reads.
* **C off.** The factorial reconstructs all evidence-dependent counts from zero. It retains the public task, DAG, function index and prior displayed verdicts for change reporting. Prior verdicts never select or justify a check. C on also retains live agreement masks, exact counts and the last outer set. No past state crosses static trials.
* **Independent controls.** Prefix gives the fixed plan full partial certificates. Greedy uses these certificates but selects the unread record occurring in the most pending source sets directly, with remaining law cost and IDs for ties. Greedy+B adds the same conflict pass. View gives the stream the same A and B and caches each unchanged agreement mask, then recomputes the count partition from those masks on each update. It keeps no previous exclusion counts. The original table_conflict and symbolic use their own representations and costs. They provide stock context only.

## What constitutes proof

For arity-specific universe H, the function signature contains predictions on **every** domain point. Equal signatures share one bit and one representative rule. Output bins per input store cumulative masks. Two binary searches select the inclusive tolerance interval of a record. This one all-functions comparison incurs one reported inference charge. Group width, search, proof assembly and index building are substantial physical work.

Let d(h) count checked disagreements, u count unread records and K be the stated fault limit. For B, take disjoint conflicting pairs among unread records in a law. Each pair requires equal inputs and disjoint closed intervals. Let p count this deterministic greedy matching. Every possible rule loses at least p future records. Pairing is conservative. It can be weaker than Opus's maximum-overlap site calculation. The loss is recomputed as records are read or edited, so both endpoints must still be unread. A single outlier cannot consume the budget more than once.

| Set | Membership | Meaning |
|---|---|---|
| U | d(h) ≤ K − p | Outer approximation, candidates still possible |
| V | Total disagreements ≤ K | Exact admissible set, generally unknown during search |
| L | d(h) ≤ K − u | Guaranteed survivors, even if every unread check fails |

Since every future miss count lies between p and u, **L ⊆ V ⊆ U**. A negative allowance denotes the empty set. When u reaches zero both bounds equal V. A singleton U identifies a law given existence. Two distinct members of L prove underdetermination. Selecting two inequivalent representatives matters because different parameter tuples can agree everywhere.

For a given query and law, intersect U with agreement masks for all checked required records to obtain G. Apply the following after the existence test.

1. A known incompatible pair of required sources proves local taint. Within ordinary inference, an empty G does too.
2. With any required record unread, withhold all other local judgments.
3. If G equals U, every admissible function supports all sources. The local result is sound.
4. If L intersects both G and its complement, two survivors witness indeterminacy. Otherwise abstain.

Use the singleton-source version for records. Across laws, one local taint is sufficient. Otherwise resolve only when every component has a verdict. All sound implies sound, and at least one indeterminate implies indeterminate. This uses the Cartesian product of admissible law choices. Shared latent constraints across laws could invalidate the construction.

### A small joint proof

Three exact observations of the same input read 0, 1 and 0. Allow two faults. Constant functions 0 and 1 both survive, so neither of the first two records is individually contradictory. A claim requiring them both is certainly tainted. In the hand fixture, B proves this from their disjoint intervals before any inference charge, after paying traversal. A alone proves it after checking those two records. The control waits for the third. None of these decisions identifies which source is false.

## Fault assumptions and epistemic states

`Session(packet, public=True)` validates the unchanged task, reads its explicit bound and relies on the published existence guarantee. It consumes one packet once. Structural validation cannot establish the truth of a promise on arbitrary evidence. The packet adapter rejects changed or missing task fields. For edited evidence or uncertain assumptions, use the separate scenario API.

| State | Inspection semantics | Scored wire behavior |
|---|---|---|
| Proven | Derived under the validated public task and existence promise | A label or witnessed law verdict |
| Conditional | Explicit scenario K, with a guaranteed survivor for each touched law | Scenario results stay outside the public adapter |
| Leading hypothesis | First possible function with fewest paid misses, with tie count | Never promoted by rank |
| Competing alternatives | Outer mask and guaranteed subset, with two witnesses when justified | Proved ambiguity is a resolved outcome |
| Contradiction | A pair conflict, proved record or joint conflict, or empty U under the assumption | Only an admissibility proof attributes a contradiction to a particular record |
| Insufficient evidence | No bound, missing paths, uncertain feasibility or inadequate proof | Unresolved |
| Withdrawn | A previously resolved status or determined rule changed or disappeared | The new answer replaces the old one, with a separate withdrawal record |

By default `Session(packet)` assumes **no K**. It preserves observations, disagreement rankings, paths and detected pair conflicts while withholding all bound-dependent verdicts. With `scenario=k`, a nonempty L proves feasibility. Without that witness the implementation abstains even if a different law already establishes taint. An empty U signals an inconsistent model or assumption. No universal statement follows from an empty feasible set. If the assumption is plausible but wrong, even exhaustive enumeration may fail to detect it. Use scenarios for sensitivity and keep their results conditional. The system estimates no probabilities.

## Revisions, exclusions and inspection

Let bucket j contain exactly the bits with j checked misses. To add agreement mask M, keep matching bits in their current buckets and shift every other bit up one bucket. Apply the inverse shift on removal. Descending order for insertion and ascending order for removal avoid moving a bit twice. Keeping every bucket, even above K, allows arbitrary sequences of corrections and reversals.

C indexes paid contributions by ID and immutable observation content (law, inputs, value and tolerance). Before each snapshot it removes deleted and changed contributions, including their disagreement bits. Corrected and reinstated versions require fresh checks. Unchanged contributions are reusable. C reconstructs current constraints and dependent claims, so obsolete clash proofs cannot persist. It saves exclusion work inside laws. It does **not** incrementally cache DAG paths or query proofs. Each snapshot has a fresh allowance. Restored bits denote functions reentering U, which need not belong to V under a tight cap.

`Report.explain(id)` exposes the status and paths, observations, charged IDs, open obligations, conflicts, reserved pairs and surviving masks by law. For bit position j, `report.states[lid].counts.index.rules[j]` identifies the function. `report.states[lid].exclusion(j)` returns the actual mismatching observations and any reserved pairs. These reasons are sufficient, sometimes redundant. `report.withdrawn` records prior conclusions and `report.restored` records newly possible functions. Keep prior reports to inspect a full history. The session retains only the prior decision map and current working state. A mere change of witnesses preserves a verdict of ambiguity.

## Costs and accounting boundary

With J tuples and D domain points, setup makes JD predictions per arity independently of observation values. Each stored mask can occupy H bits. For n observations of a law, agreement masks and buckets require O(nH) bits plus Python object overhead. Moving disagreement bits scans O(n) masks per update. The same-site pass can inspect O(n²) pairs. Matching is rescanned after checks. The adaptive controller rescans pending query incidences on every choice. The fixed planner may inspect 256 subsets for eight laws. These costs explain why fewer reported checks need not translate to lower CPU or memory.

The public process boundary is `python3 -m synthesis.adapter ABC`. Stage only Genesis's public `contract/` and the package's `__init__.py`, `adapter.py`, `engine.py`, `space.py` and `reasoning.py`. Supply one validated `genesis.packet/2` byte string on stdin and collect one canonical `genesis.answer/2` on stdout. The process has no seed, answer key, filesystem dependency for data, network call or model call. It does not register an eighth system or alter the official manifest.

A future supervisor needs a pinned executable and module hashes, policy, packet digest and bytes, resource limits, and a decision on whether precomputation is reusable. It should enforce limits outside the investigator, including setup, scheduling, native library work, output, peak memory and cleanup. Record the input and output hashes, observed resource counts, exit or limit status, and enforcement version separately. Keep the current `work` fields as diagnostics. For revisions, authorize a session ID, sequence number, per-update and cumulative allowances, release one edit at a time and reset between worlds. No unpublished interface is assumed.
