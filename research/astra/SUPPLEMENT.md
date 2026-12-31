# Expanded protocol | Group A

The clarified brief asks whether fundamental changes can improve Rhizome
over strong conventional reasoning systems. This supplement is recorded
**before measuring any implementation**. The earlier [protocol](PREREGISTRATION.md)
still governs its five policies. Since then I have read the original backend
and Genesis control code, looked up related literature and tested sandbox
startup with a print statement. I have neither run candidates nor consulted
other groups, other experimental branches or the frozen results for design.

## Selection before measurement

Prefer (i) a checkable proof of correctness under the public semantics,
(ii) an identifiable effect against a matched conventional control,
(iii) applicability under scarcity and (iv) a plausible route to the pilot.
Scores below are prior judgments, 0 (weak) to 2 (strong), summed with equal
weight. Break ties in favor of fewer new assumptions. Implement the top three
together and separate their contributions. Do not equate a lower logical
charge with lower CPU cost.

| Rank | Mechanism and predicted benefit | i | ii | iii | iv | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | **Bounded proof**. Maintain an inner and outer set of admissible explanations while reading individual records. Divert checks once the relevant claim is proved. Partial evidence should buy extra complete decisions. | 2 | 2 | 2 | 2 | 8 |
| 2 | **Compilation**. Collapse extensionally identical rules, index allowable predictions as bitmaps and propagate fault thresholds. A single pass should saturate stock inference budgets, potentially at high startup cost. | 2 | 2 | 2 | 1 | 7 |
| 3 | **Adaptive allocation**. Treat open queries as hyperedges over laws. Reweight by distance from completion after every solved law. Expect better allocation than price or static fan-out. | 2 | 2 | 2 | 1 | 7 |
| 4 | **Revision ledger**. Keep minimal sets of assumptions behind each judgment. On retraction, invalidate exactly the dependent proofs and recompute. Predict smaller update cost with localized changes. Genesis supplies no edit stream or retraction costs. | 2 | 1 | 0 | 2 | 5 |
| 5 | **Active measurement**. Select the next input by entropy of surviving predictions. Could split ambiguous explanations faster. Requires a noise prior and an intervention channel absent here. | 1 | 1 | 1 | 1 | 4 |
| 6 | **Rule synthesis**. Compose typed operators and penalize description length to discover out-of-family mechanisms. Changes the answer space and needs independently generated out-of-family cases. | 0 | 1 | 1 | 1 | 3 |

## Additional comparisons

Use the same 190 packet conditions as the first protocol. Keep stock limits
for the original 40. For the other 150 change only the public inference limit
as specified earlier, retaining the exact same semantic reference. Use all six
unchanged Genesis controls (table, symbolic, graph, graph_degree, rhizome,
rhizome_shuffled) for context. These are exploratory runs with the Phase Zero
sandbox and individual answer scorer, outside the official manifest protocol.
Use the same isolation, CPU/memory limits and input bytes per comparison.
Verify original packet/truth pairs before changing any allowance. No learning,
private material, generator metadata, answer statistics or timing in policies.

Additional policies share Compilation, BFS traces and the same answer logic.

* **Plan** exhaustively chooses the affordable subset of laws maximizing the
  number of fully covered traced queries, then total query-law incidences,
  then lower cost, then lexical order. This conventional control is exact for
  static full coverage, not for the unknown benefits of early contradictions.
  At eight laws, it examines at most 256 subsets. Allow early taint as usual.
* **Prefix** spends residual budget too. Read the Plan subset first, then
  other laws by cost and ID. Within each law use descending static query
  frequency of the source record, then ID. Apply the same inner/outer
  certificates as Bounded proof. This separates a good static plan with
  partial deduction from the benefit of dynamic prioritization.
* **Frontier** is Bounded proof. After each record, score unfinished laws by
  reciprocal unresolved law counts as in Adaptive, divided by unread record
  count. A query needs only those laws whose local verdicts remain unknown.
  Within the chosen law take the record in most such queries, then lowest ID.
  If no query needs work, finish cheapest laws. **Masked** uses the identical
  selection sequence but emits conclusions only from finished laws. This is
  an output ablation, not a cheaper controller.
* Use ascending cost then ID to break law priority ties. Shuffle by a fixed
  cyclic permutation of law labels generated with seed 0, preserving query
  sizes, sharing pattern and the degree multiset. Retire truly closed queries
  but do not correct the scrambled priorities. Wait retains a query as open
  until all its laws finish. All policies assume some admissible rule per law.

**Additional decision rules.** Apply the original validity gates to every
new policy. Replay each in a fresh process. Report cold process CPU, wall
time and peak RSS distributions, including compilation and answer I/O. Compare
Compilation (Cheap) to all original controls for stock baseline and inference-1.
Call it an engineering win only with full coverage on both, strictly higher
mean claim coverage at inference-1 than every original control, and median
CPU and RSS each at most 2× the lowest corresponding full-coverage baseline
median on stock baseline. Include a direct scalar exhaustive cross-check of
the compiled predicates. Report predictions and group charges separately.

Apply the original Adaptive threshold unchanged. For a broader recommendation,
also require at least +5 percentage points against Plan and wins on 8/10
seed means. Apply the same 5-point and 8/10 gates to Frontier separately
against Plan, Prefix and Adaptive. Measure Frontier minus Masked to isolate
partial deduction. Report all contrasts including failures. Time and memory
are diagnostics, never tie-breakers. Analyze all stress cases equally, and
cluster descriptive comparisons by seed. Do not treat correlated cases as
independent replications. No sealed data or LLMs.

## Original architecture control

On the unchanged in-memory Many-Worlds seed, use the snapshot at each distinct
node birth year and every available origin. Give the original self-avoiding
walk and a uniform walk the same 1, 2 and 4 step limits. Enumerate the exact
choice tree (exercise the actual method) and compare mean probability of
ending at a **different** node with both quote and provenance, probability
of crossing method flavor at the endpoint, and mean reported discovery score.
Count no result as zero. Compare deterministic BFS stopping at the nearest
such cited node within the step radius as a reachability bound, recording
that its search work differs. Expect tension to favor method crossing, with
no guaranteed improvement in citation retrieval. Check visibility against
snapshot node/edge dates. These are retrieval proxies, not human serendipity
or evidence about the truth of a physical theory.
