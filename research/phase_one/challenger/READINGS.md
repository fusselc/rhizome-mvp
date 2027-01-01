# How open wordings in the preregistration are read

Committed with the frozen code, before any evaluation seed existed. `PREREGISTRATION.md` is
unchanged. Each line fixes one reading that the plan left open.

They were written after we had seen all experiments on calibration seeds, so they are blind to the
evaluation seeds but not to the likely outcome. On calibration data H2, H7, H8, H9, H10, H12 and H14
failed under these readings. No prediction was changed because of that.

- **H2, "cheapest historical system".** The official systems, Group A's and Group B's, as they were
  published. The versions we gave caches to are shown next to them and do not enter the verdict.
- **H2, peak RSS.** Two measures, and both must pass. The sandbox's `ru_maxrss`, as planned, and the
  peak read from inside the process (`VmHWM`), because a child inherits `ru_maxrss` from the launcher
  and so cannot show less than the launcher's own size.
- **H4, "full-solve CPU".** The warm measure decides, with the two arms alternating in one process,
  because the threshold (2%) is below the noise between processes. The cold ratio is shown. A full
  solve has to read every record anyway, so this half of H4 follows almost from the design. The
  budgeted half is the informative one.
- **H4, H7, H8, H9 to H14.** Point estimates decide, with intervals shown where seeds are clusters.
  H6 and H6s are decided by the interval, as planned.
- **H5, CPU.** Must pass at each of the three withdrawal rates. "Excluding reports" is the time to
  apply the events. Time with a full report after every event is shown separately.
- **H10, "copied three times".** The wrong reading arrives in three records in total. Cases of
  official size decide. Five-record cases and one to six copies are shown.
- **H11.** Our own cases decide. Official worlds are shown, since we did not choose their prior.
- **H12, "shared reachability sets".** Sets only, as worded. The comparison in which both sides also
  produce source chains is shown beside it and is the fairer one for this task.
- **H12, "2,000 or more claims".** Every size from 2,000 up must pass.
- **H13, "cached claim verdicts".** All verdicts cached for the world, per withdrawn record,
  including claims that lose one of their own sources.
- **H14, "linearly".** Log-log slope between 8 and 64 times the published size within 0.8 and 1.2.
  Cost includes building indexes.

Changes to the plan made before the freeze, none of them after seeing an evaluation seed:

- Timing repeats in the kernel selection were cut from five to three.
- Added: the `allowance` experiment (our records priced in `table`'s unit), peak memory read from
  inside the process, abstention on official worlds, and the fault bound read off the data.
- The `static` arm was redesigned on calibration seeds (`CALIBRATION.md`).
- Three optimisations of the winning kernel after selection: modular rules by rotation, one bitmap
  per distinct reading, and rule names listed in one pass. Selection is rerun on the frozen code.
