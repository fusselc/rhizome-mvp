# Deviations from the preregistered plan

Changes made before the freeze are listed at the end of `READINGS.md`. These came after it.

1. **Group A's index is now kept warm, and H3 flips from "holds" to "fails".** H3 compares systems
   "with everything warm", and we had promised historical systems every cache they could have had. In
   the frozen run only the official systems' caches were switched on. Group A's solver compiles its
   rule index again inside every call, which is nearly all of its 95 ms. We noticed this after seeing
   the results. `evaluate.warm_indexed` keeps that index between calls and changes nothing else. H3
   is decided on the corrected measure. The frozen outcome stays in `verdicts.json` under
   `as_frozen`, and the frozen data in `results/warm.json`. The correction goes against us.

2. **The standing rules dropped a criterion, and it is back.** The first version of
   `REJECTION-CRITERIA.md` asked for a cost ratio of at most 0.8 before adopting the competitor and
   left out the second half of H2, at most 0.25 above the floor process. It was written before we
   opened the evaluation results, but after calibration had shown that half to fail. Left that way,
   our competitor would have passed a rule it fails as preregistered. The file now asks for both.

3. **The kernel selection was rerun on the frozen code**, as planned, into
   `results/bakeoff_frozen.json`. The original stays in `results/bakeoff.json`.

4. **Tests in `test_counterexamples.py` were added after the freeze.** They use the official oracle
   only and touch no evaluated code.

No seed was dropped, no run was repeated to get another number, and the solver, scheduler, kernels,
stream adapter and case builders are byte for byte those of the freeze commit.
