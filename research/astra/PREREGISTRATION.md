# Astra | Research Group A | Initial protocol

Starting revision `46864a70d0f878faa1649685ed2e93aa859f5ce1`.
This is the initial record, before building, inspecting or evaluating candidate
implementations. Inputs for this plan are the supplied revision's project and
Phase Zero READMEs, public contract and profile definitions. The base commit
message already discloses ties at generous allowances and a shortcut risk.
No candidate results were used to set these criteria. Keep this file unchanged.
Record deviations and negative results alongside the eventual report.

## Question and predictions

Can an investigator decide more **queried claims with complete provenance**
by spending scarce inference on the laws that still matter to those claims?
In Genesis each law can have many admissible explanations. A source can be
disputed even though the whole claim is certainly tainted. Preserve joint
alternatives within each law and the chain to every source.

1. **Representation.** Index the published rule space by input and predicted
   output. One comparison of a record with the whole group can update all
   admissible alternatives. I expect exact agreement with exhaustive scoring
   and saturation even at the stock 1% inference allowance. This is a prediction
   about the work definition. Count physical costs separately.
2. **Allocation.** Recomputing law priorities from open queries after each
   completed law should outperform both ignoring provenance and using static
   popularity, especially when laws are shared. Distorting which laws are
   connected to which queries should reduce that gain.
3. **Early proof.** Closing a query as soon as one law rules out simultaneous
   agreement on all its sources should help under partial inference. The
   effect should shrink on worlds without faults. No inference policy should
   repair a missing source trace.

## Fixed comparison

Use a separate public-development study. Do not change the six-system harness,
inspect competing branches, run private worlds or use truth for selection
inside an investigator. Give each policy the same packet, query order,
metered backward walks of `derived_from` only, exact grouped inference,
and proof checks. Ignore mentions. Charge every followed link and each
record/group check. Only start whole laws that fit. Break ties deterministically.

| Policy | Next affordable law |
| --- | --- |
| Cheap | Fewest records |
| Popular | Most completely traced queries touching it per record, fixed at the start |
| Adaptive | Sum of reciprocal remaining law counts over still-open traced queries touching it, divided by record count |
| Shuffled | Adaptive priority on deterministically scrambled dependencies, keeping true sources for proof |
| Wait | Adaptive with no early taint decisions until every source law is complete |

Compare by paired packet. Use public development seeds 1 through 10 for
baseline, faults-none, faults-max, open-common and chains-deep. Repeat with
inference capped at 25%, 50% and 75% of a single pass over all records
(round down), leaving traversal unchanged. These extra stress conditions
deliberately test allocation below the expected saturation point. They are
**outside the official benchmark**. Also check unmodified baseline,
inference-1, traversal-2 and nothing on the same seeds. Use all specified
cases, including ties and failures. No tuning on these runs.

## Decision rule

* Reject a policy for any malformed answer, wrong resolved item, invalid or
  incomplete resolved chain set, overspend, nondeterminism on replay, or
  incomplete answer at full allowances. Check with the supplied contract and
  independent reference labels and witnesses. Test joint disagreement,
  equivalent rules, irrelevant mentions and zero budgets separately.
* Primary metric is correctly resolved queries divided by all queries. Count
  silence as zero. Average packet fractions equally across the 150 stress
  cases. Also report paired wins/ties/losses, per-seed differences, breakdowns
  by profile and cap, law and record coverage, inference and traversal counts.
  Report resource observations separately from logical charges.
* Advance Adaptive to a fresh evaluation only if it clears the checks,
  beats **each** of Cheap, Popular and Shuffled by at least 5 percentage
  points on that mean, and beats the stronger real baseline (higher mean of
  Cheap and Popular) on at least 8 of the 10 seed averages. Five points is
  the minimum improvement I would pursue for the added scheduling complexity.
  Otherwise retain the better simple baseline, preferring Cheap in a tie.
  Wait is a mechanism check. Report Adaptive minus Wait overall and by fault
  profile regardless of direction.
* These are repeated, related development cases. Report descriptive effects,
  including reversals, without claims of generalization, architectural
  superiority, user benefit or an approved sealed evaluation.
