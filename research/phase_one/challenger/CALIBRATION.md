# Calibration log

Everything here used dev seeds 3001–3010 only. Nothing here is evidence for the hypotheses.

## Choice of kernel

Rule and gate as preregistered. Data: `results/bakeoff.json`, produced by
`python3 -m challenger.bakeoff`. Medians over ten worlds.

| Kernel | Label errors | Full solve, CPU ms | Per stream event, CPU ms | Peak memory, KiB | Score (lower is better) |
|---|---:|---:|---:|---:|---:|
| **counts** | 0 of 9,131 | 5.2 | 0.045 | 212 | **1.35** |
| consensus | 0 of 9,131 | 7.6 | 1.53 | 87 | 3.68 |
| sql | 0 of 9,131 | 211 | 31.3 | 4,198 | 110.8 |

`counts` is selected. Its advantage is almost entirely in revision. On a one-off solve `consensus`
is within 1.5 times of it and needs 2.5 times *less* memory, so for a task without withdrawals
the two are close.

After the selection the modular lanes of `counts` were made faster, and the counting functions
were moved out of the class so the scheduler can use them. Neither changes an answer.

## Choice of adaptive scoring

Queried-claim coverage in percent at 25, 50 and 75% of the records, then pooled, over ten worlds
and the five stress profiles. All variants share the optimistic planner and differ in which query
they go for and which of its records they read first.

| Variant | 25 | 50 | 75 | Pooled |
|---|---:|---:|---:|---:|
| **queries settled per record, most shared record first** | 30.6 | 68.4 | 96.7 | **65.2** |
| the same, one record added to the cost per law | 31.1 | 68.7 | 96.9 | 65.6 |
| the same, two records added per law | 31.3 | 67.9 | 97.4 | 65.5 |
| square root of queries settled, per record | 27.9 | 65.8 | 95.3 | 63.0 |
| cheapest query | 25.3 | 61.5 | 94.1 | 60.3 |
| queries per record, most discriminating record first | 29.3 | 67.4 | 96.2 | 64.3 |
| square root, most discriminating first | 27.9 | 64.2 | 94.9 | 62.3 |
| cheapest, most discriminating first | 25.0 | 59.1 | 92.0 | 58.7 |
| chosen variant, first candidate rule assumed true, not the median | 26.5 | 67.0 | 96.7 | 63.4 |
| chosen variant, a bit near the middle assumed true | 29.8 | 67.6 | 96.0 | 64.5 |

The chosen variant is the simplest of the three that are level at the top. The 0.4 points that an
extra cost term adds are not worth a tuned constant.

For comparison on the same cases: Group A's Frontier 28.9 / 62.9 / 94.1, pooled 62.0; Prefix 49.7;
Plan 48.9. We saw these numbers before the freeze. They come from calibration seeds and will not
be reported as results.

## Choice of static order

| Variant | Pooled, strict | Pooled, skipping finished laws |
|---|---:|---:|
| planner run on an imagined world where every record agrees | 43.2 | 43.4 |
| whole laws, most queries per record first | 44.7 | 44.9 |
| the same, records spread over inputs | 44.4 | 44.6 |
| the same, at most 10 records per law at first | 44.3 | 45.3 |
| the same, at most 8 | 39.7 | 40.8 |
| **best set of whole laws for the known budget** | **50.5** | **50.7** |

No order that ignores the values came near the adaptive arm. At this point we expect H7 to fail.
