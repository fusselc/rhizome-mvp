# Tables

Written by `challenger.analyse`. Do not edit.

## Full solves, baseline profile

| system | cold CPU ms | ours / theirs | above floor ms | sandbox RSS MiB | own peak RSS MiB | warm CPU ms | laws % | claims % | traces % | wrong |
|---|---|---|---|---|---|---|---|---|---|---|
| counts | 42.00 | 1.00 (1.00 to 1.00) | 9.00 | 15.15 | 15.67 | 2.19 | 100.00 | 100.00 | 100.00 | 0 |
| counts:adaptive_clash | 45.00 | 0.92 (0.91 to 0.93) | 12.50 | 15.39 | 15.86 | 2.52 | 100.00 | 100.00 | 100.00 | 0 |
| floor | 32.00 | 1.28 (1.25 to 1.30) | 0.00 | 14.81 | 15.06 |  | 0.00 | 0.00 | 0.00 | 0 |
| official:table | 78.00 | 0.53 (0.52 to 0.54) | 45.00 | 15.19 | 15.77 | 14.00 | 100.00 | 100.00 | 100.00 | 0 |
| official:table_conflict | 77.50 | 0.53 (0.53 to 0.55) | 45.00 | 15.20 | 15.76 | 12.40 | 100.00 | 100.00 | 100.00 | 0 |
| official:symbolic | 60.50 | 0.67 (0.64 to 0.71) | 29.00 | 15.17 | 15.71 | 17.53 | 100.00 | 100.00 | 100.00 | 0 |
| official:graph | 120.00 | 0.34 (0.33 to 0.35) | 88.00 | 15.07 | 15.57 | 12.49 | 100.00 | 100.00 | 100.00 | 0 |
| official:graph_degree | 121.00 | 0.34 (0.33 to 0.35) | 88.50 | 15.07 | 15.60 |  | 100.00 | 100.00 | 100.00 | 0 |
| official:rhizome | 123.50 | 0.33 (0.33 to 0.34) | 91.50 | 15.06 | 15.57 | 12.44 | 100.00 | 100.00 | 100.00 | 0 |
| official:rhizome_shuffled | 126.00 | 0.33 (0.32 to 0.34) | 93.50 | 15.07 | 15.59 |  | 100.00 | 100.00 | 100.00 | 0 |
| cached:table | 60.00 | 0.69 (0.68 to 0.71) | 27.00 | 15.27 | 15.78 |  | 100.00 | 100.00 | 100.00 | 0 |
| cached:table_conflict | 61.00 | 0.68 (0.67 to 0.69) | 28.00 | 15.32 | 15.79 |  | 100.00 | 100.00 | 100.00 | 0 |
| cached:symbolic | 63.50 | 0.66 (0.61 to 0.70) | 30.50 | 15.18 | 15.70 |  | 100.00 | 100.00 | 100.00 | 0 |
| cached:graph | 58.50 | 0.71 (0.69 to 0.72) | 25.50 | 15.15 | 15.60 |  | 100.00 | 100.00 | 100.00 | 0 |
| cached:rhizome | 59.00 | 0.70 (0.68 to 0.72) | 26.00 | 15.19 | 15.58 |  | 100.00 | 100.00 | 100.00 | 0 |
| astra:frontier | 152.00 | 0.28 (0.27 to 0.28) | 119.00 | 23.97 | 24.55 | 95.12 | 100.00 | 100.00 | 100.00 | 0 |
| astra:prefix | 147.00 | 0.29 (0.28 to 0.29) | 114.00 | 23.97 | 24.57 |  | 100.00 | 100.00 | 100.00 | 0 |
| astra:plan | 148.00 | 0.28 (0.27 to 0.29) | 115.00 | 23.97 | 24.56 |  | 100.00 | 100.00 | 100.00 | 0 |
| cell:table/id/constraint | 58.50 | 0.71 (0.69 to 0.72) | 26.00 | 15.27 | 15.78 | 11.78 | 100.00 | 100.00 | 100.00 | 0 |
| cell:early/id/constraint | 59.00 | 0.71 (0.70 to 0.72) | 26.00 | 15.18 | 15.79 | 14.39 | 100.00 | 100.00 | 100.00 | 0 |
| cell:early/id/constraint+spread | 58.50 | 0.71 (0.69 to 0.72) | 26.00 | 15.20 | 15.79 | 11.99 | 100.00 | 100.00 | 100.00 | 0 |
| cell:graph/id/constraint | 56.00 | 0.74 (0.72 to 0.75) | 24.00 | 15.19 | 15.62 | 9.23 | 100.00 | 100.00 | 100.00 | 0 |

## Warm CPU, one process, as frozen (Group A compiles its index again in every call)

| system | ms per world | ours / theirs |
|---|---|---|
| counts | 2.19 | 1.00 (1.00 to 1.00) |
| counts:adaptive_clash | 2.52 | 0.88 (0.86 to 0.89) |
| counts@25 | 13.37 | 0.17 (0.16 to 0.18) |
| astra:frontier | 95.12 | 0.02 (0.02 to 0.02) |
| astra:frontier@25 | 96.07 | 0.02 (0.02 to 0.02) |
| astra:prefix@25 | 95.60 | 0.02 (0.02 to 0.02) |
| official:table | 14.00 | 0.16 (0.15 to 0.16) |
| official:table_conflict | 12.40 | 0.18 (0.18 to 0.19) |
| official:symbolic | 17.53 | 0.12 (0.11 to 0.13) |
| official:graph | 12.49 | 0.17 (0.16 to 0.19) |
| official:rhizome | 12.44 | 0.18 (0.17 to 0.19) |
| cell:table/id/constraint | 11.78 | 0.19 (0.18 to 0.20) |
| cell:early/id/constraint | 14.39 | 0.16 (0.15 to 0.16) |
| cell:early/id/constraint+spread | 11.99 | 0.19 (0.18 to 0.20) |
| cell:graph/id/constraint | 9.23 | 0.25 (0.22 to 0.26) |

## Warm CPU, one process, Group A's index kept between calls

| system | ms per world | ours / theirs |
|---|---|---|
| counts | 2.44 | 1.00 (1.00 to 1.00) |
| counts@25 | 10.60 | 0.23 (0.22 to 0.25) |
| astra:frontier | 4.76 | 0.53 (0.51 to 0.55) |
| astra:frontier@25 | 1.71 | 1.43 (1.36 to 1.49) |
| astra:prefix | 0.54 | 4.60 (4.52 to 4.77) |
| astra:prefix@25 | 0.74 | 3.33 (3.27 to 3.44) |

Compiling Group A's index takes about 90 ms per process. Its plain full solve then saves 1.90 ms per world against ours, so it pays for itself after about 48 worlds in one process.

## Record budget, pooled over five profiles and 25/50/75%

| system | queried claims % | laws % | records % | claims not queried % | CPU ms (Group A: index included) | wrong |
|---|---|---|---|---|---|---|
| counts:adaptive | 66.35 | 35.19 | 47.79 | 55.22 | 17.72 | 0 |
| counts:adaptive_clash | 67.31 | 36.25 | 48.00 | 55.72 | 17.84 | 0 |
| counts:static | 52.10 | 46.64 | 47.78 | 48.61 | 2.05 | 0 |
| counts:static_skip | 52.81 | 45.56 | 47.74 | 48.94 | 2.62 | 0 |
| astra:cheap | 27.84 | 50.86 | 42.34 | 38.02 | 100.89 | 0 |
| astra:popular | 47.51 | 47.72 | 46.50 | 47.24 | 98.27 | 0 |
| astra:adaptive | 50.02 | 47.31 | 46.52 | 47.21 | 100.23 | 0 |
| astra:shuffled | 31.63 | 49.86 | 45.62 | 41.59 | 101.65 | 0 |
| astra:wait | 43.53 | 47.14 | 46.46 | 47.34 | 99.76 | 0 |
| astra:plan | 50.33 | 47.03 | 47.09 | 47.64 | 101.37 | 0 |
| astra:prefix | 51.15 | 47.58 | 48.02 | 48.48 | 98.20 | 0 |
| astra:frontier | 63.59 | 33.42 | 44.45 | 52.88 | 99.41 | 0 |
| astra:masked | 13.63 | 18.67 | 18.40 | 16.93 | 98.44 | 0 |
| official:table | 0.00 | 0.00 | 0.00 | 0.00 | 0.52 | 0 |
| official:symbolic | 0.00 | 0.00 | 0.00 | 0.00 | 0.30 | 0 |
| official:graph | 0.00 | 0.00 | 0.00 | 0.00 | 1.23 | 0 |
| official:rhizome | 0.00 | 0.03 | 0.00 | 0.00 | 1.43 | 0 |

## Queried claims % by profile

| system | baseline | faults-none | faults-max | open-common | chains-deep |
|---|---|---|---|---|---|
| counts:adaptive | 64.50 | 64.44 | 72.38 | 61.69 | 68.76 |
| counts:adaptive_clash | 65.29 | 64.44 | 74.42 | 62.20 | 70.19 |
| counts:static | 50.24 | 48.15 | 58.12 | 50.24 | 53.73 |
| counts:static_skip | 51.08 | 48.25 | 59.29 | 50.93 | 54.50 |
| astra:cheap | 24.47 | 23.49 | 40.08 | 24.42 | 26.72 |
| astra:popular | 45.90 | 42.67 | 54.07 | 45.77 | 49.13 |
| astra:adaptive | 48.78 | 45.13 | 57.35 | 48.68 | 50.16 |
| astra:shuffled | 30.93 | 26.22 | 39.58 | 30.93 | 30.50 |
| astra:wait | 44.37 | 45.13 | 43.15 | 44.37 | 40.66 |
| astra:plan | 49.21 | 46.30 | 56.38 | 49.07 | 50.71 |
| astra:prefix | 49.84 | 47.06 | 57.51 | 49.63 | 51.69 |
| astra:frontier | 62.38 | 58.57 | 71.43 | 59.44 | 66.11 |
| astra:masked | 13.04 | 11.24 | 15.85 | 16.46 | 11.56 |
| official:table | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| official:symbolic | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| official:graph | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| official:rhizome | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## Queried claims % by cap

| system | 25 | 50 | 75 |
|---|---|---|---|
| counts:adaptive | 32.56 | 70.38 | 96.13 |
| counts:adaptive_clash | 33.59 | 71.83 | 96.51 |
| counts:static | 25.14 | 52.57 | 78.57 |
| counts:static_skip | 25.65 | 53.05 | 79.73 |
| astra:cheap | 11.49 | 25.13 | 46.89 |
| astra:popular | 20.71 | 46.94 | 74.87 |
| astra:adaptive | 23.06 | 50.44 | 76.56 |
| astra:shuffled | 12.06 | 29.13 | 53.70 |
| astra:wait | 16.41 | 42.84 | 71.35 |
| astra:plan | 23.71 | 50.97 | 76.32 |
| astra:prefix | 24.56 | 51.52 | 77.37 |
| astra:frontier | 30.84 | 65.63 | 94.29 |
| astra:masked | 5.19 | 10.78 | 24.92 |
| official:table | 0.00 | 0.00 | 0.00 |
| official:symbolic | 0.00 | 0.00 | 0.00 |
| official:graph | 0.00 | 0.00 | 0.00 |
| official:rhizome | 0.00 | 0.00 | 0.00 |

## Same unit as `table`: claims % / laws % at a share of the official allowance

| system | 1% | 2% | 5% |
|---|---|---|---|
| official:table | 19.8 / 38.8 | 64.0 / 81.7 | 100.0 / 100.0 |
| official:table_conflict | 21.7 / 37.9 | 61.3 / 82.5 | 100.0 / 100.0 |
| official:symbolic | 12.8 / 24.6 | 37.9 / 57.1 | 89.5 / 95.4 |
| official:graph | 4.4 / 15.4 | 18.7 / 38.8 | 84.2 / 93.3 |
| official:graph_degree | 10.0 / 18.3 | 26.6 / 37.1 | 84.9 / 90.4 |
| official:rhizome | 10.7 / 20.4 | 23.3 / 38.3 | 84.6 / 90.8 |
| official:rhizome_shuffled | 10.4 / 21.2 | 22.5 / 35.8 | 81.6 / 87.9 |
| cell:table/id/constraint | 22.8 / 42.1 | 78.6 / 90.8 | 100.0 / 100.0 |
| cell:early/id/constraint | 40.9 / 60.8 | 100.0 / 100.0 | 100.0 / 100.0 |
| cell:early/id/constraint+spread | 42.9 / 65.8 | 100.0 / 100.0 | 100.0 / 100.0 |
| cell:graph/id/constraint | 7.8 / 22.1 | 27.2 / 48.3 | 95.2 / 97.9 |
| counts:adaptive | 20.4 / 10.0 | 49.4 / 24.6 | 99.8 / 87.1 |
| counts:static | 16.4 / 14.2 | 37.8 / 32.5 | 93.8 / 86.2 |

## Reading until every query is settled

| profile | records | records read | records saved % | extra CPU ms | break-even ms per record | laws still recovered % | claims % |
|---|---|---|---|---|---|---|---|
| baseline | 99.00 | 73.50 | 25.61 | 21.11 | 0.86 | 60.83 | 99.92 |
| faults-none | 103.00 | 75.50 | 25.90 | 22.30 | 0.82 | 65.83 | 100.00 |
| faults-max | 91.00 | 64.00 | 31.97 | 16.70 | 0.59 | 41.25 | 100.00 |
| open-common | 99.00 | 78.00 | 20.53 | 22.57 | 1.14 | 53.75 | 99.92 |
| chains-deep | 99.00 | 68.50 | 32.08 | 21.54 | 0.68 | 50.00 | 99.84 |

## Revision, applying events only: CPU ms per world

| system | no withdrawal | 10% | 30% |
|---|---|---|---|
| recompute | 112.31 | 112.29 | 137.50 |
| live | 9.52 | 19.32 | 38.22 |
| view | 25.52 | 26.80 | 29.94 |
| ledger | 9.76 | 12.05 | 17.84 |
| counts | 1.50 | 1.45 | 1.57 |

## Revision, full report after every event: CPU ms per world

| system | no withdrawal | 10% | 30% |
|---|---|---|---|
| recompute | 202.67 | 204.07 | 229.22 |
| live | 98.48 | 108.97 | 129.58 |
| view | 116.23 | 117.61 | 125.03 |
| ledger | 98.41 | 102.70 | 114.46 |
| counts | 124.96 | 124.91 | 130.87 |

## Revision, one audit at the end: CPU ms per world

| system | no withdrawal | 10% | 30% |
|---|---|---|---|
| recompute | 93.13 | 80.48 | 53.11 |
| live | 96.20 | 80.00 | 54.63 |
| view | 18.57 | 15.59 | 11.24 |
| ledger | 12.29 | 11.17 | 8.58 |
| counts | 0.23 | 0.21 | 0.20 |

## Traced memory for eight live laws, KiB

| system | held at the end | peak | ours / theirs, held |
|---|---|---|---|
| recompute | 137.44 | 533.24 | 2.13 (1.72 to 2.56) |
| live | 137.33 | 399.09 | 2.13 (1.72 to 2.56) |
| view | 3,070.71 | 3,081.78 | 0.10 (0.10 to 0.10) |
| ledger | 1,857.73 | 1,862.43 | 0.16 (0.16 to 0.16) |
| counts | 297.13 | 302.40 | 1.00 (1.00 to 1.00) |

## Assumed fault bound against true faults: wrong share of definite labels, %

| true faults | K = 0 | K = 1 | K = 2 | K = 3 | K = 4 | K = 5 | K = least | K = least+1 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 1 | 10.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.06 | 0.00 |
| 2 | 0.00 | 10.81 | 0.00 | 0.00 | 0.00 | 0.00 | 0.08 | 0.00 |
| 3 | 0.00 | 0.00 | 8.47 | 0.00 | 0.00 | 0.00 | 0.20 | 0.00 |
| 4 | 0.00 | 0.00 | 21.62 | 9.95 | 0.00 | 0.00 | 0.52 | 0.05 |
| 5 | 0.00 | 0.00 | 0.00 | 36.11 | 18.49 | 0.00 | 1.72 | 0.00 |

## Assumed fault bound against true faults: laws where no rule fits, %

| true faults | K = 0 | K = 1 | K = 2 | K = 3 | K = 4 | K = 5 | K = least | K = least+1 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 1 | 99.25 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 2 | 100.00 | 99.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 3 | 100.00 | 100.00 | 97.25 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 4 | 100.00 | 100.00 | 99.00 | 94.50 | 0.00 | 0.00 | 0.00 | 0.00 |
| 5 | 100.00 | 100.00 | 100.00 | 99.00 | 87.25 | 0.00 | 0.00 | 0.00 |

## Assumed fault bound against true faults: labels that are definite, %

| true faults | K = 0 | K = 1 | K = 2 | K = 3 | K = 4 | K = 5 | K = least | K = least+1 |
|---|---|---|---|---|---|---|---|---|
| 0 | 100.00 | 97.60 | 90.12 | 78.23 | 61.54 | 47.27 | 100.00 | 97.60 |
| 1 | 0.57 | 99.81 | 96.07 | 87.04 | 74.20 | 58.80 | 99.89 | 96.24 |
| 2 | 0.00 | 0.71 | 98.98 | 93.32 | 83.04 | 68.31 | 99.14 | 93.47 |
| 3 | 0.00 | 0.00 | 2.27 | 97.37 | 89.61 | 75.93 | 97.77 | 89.99 |
| 4 | 0.00 | 0.00 | 0.71 | 3.88 | 94.35 | 81.73 | 95.66 | 82.94 |
| 5 | 0.00 | 0.00 | 0.00 | 0.69 | 7.33 | 88.95 | 92.96 | 77.06 |

## Assumed fault bound against true faults: wrong settled laws / settled laws

| true faults | K = 0 | K = 1 | K = 2 | K = 3 | K = 4 | K = 5 | K = least | K = least+1 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 / 277 | 0 / 242 | 0 / 194 | 0 / 147 | 0 / 106 | 0 / 78 | 0 / 277 | 0 / 242 |
| 1 | 2 / 2 | 0 / 268 | 0 / 221 | 0 / 174 | 0 / 135 | 0 / 101 | 2 / 270 | 0 / 221 |
| 2 | 0 / 0 | 1 / 1 | 0 / 268 | 0 / 213 | 0 / 165 | 0 / 112 | 1 / 269 | 0 / 213 |
| 3 | 0 / 0 | 0 / 0 | 2 / 2 | 0 / 235 | 0 / 182 | 0 / 132 | 2 / 237 | 0 / 182 |
| 4 | 0 / 0 | 0 / 0 | 3 / 3 | 7 / 7 | 0 / 231 | 0 / 163 | 10 / 241 | 0 / 163 |
| 5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 11 / 11 | 0 / 197 | 11 / 208 | 0 / 141 |

## One wrong source in m copies, K = 2

| records besides | m | true rule excluded % | no rule fits % | definite labels | wrong | laws with a wrong label % | wrong, counted by source | laws with a wrong label after one copy is withdrawn % |
|---|---|---|---|---|---|---|---|---|
| official | 1 | 0.00 | 0.00 | 5276 | 0 | 0.00 | 0 | 0.00 |
| official | 2 | 0.00 | 0.00 | 5799 | 0 | 0.00 | 0 | 0.00 |
| official | 3 | 100.00 | 96.50 | 189 | 68 | 3.50 | 0 | 0.00 |
| official | 4 | 100.00 | 96.50 | 194 | 81 | 3.50 | 0 | 3.50 |
| official | 5 | 100.00 | 96.50 | 212 | 96 | 3.50 | 0 | 3.50 |
| official | 6 | 100.00 | 97.00 | 199 | 94 | 3.00 | 0 | 3.00 |
| 5 | 1 | 0.00 | 0.00 | 1616 | 0 | 0.00 | 0 | 0.00 |
| 5 | 2 | 0.00 | 0.00 | 2384 | 0 | 0.00 | 0 | 0.00 |
| 5 | 3 | 100.00 | 68.00 | 978 | 601 | 32.00 | 0 | 0.00 |
| 5 | 4 | 100.00 | 71.00 | 1001 | 657 | 29.00 | 0 | 29.00 |
| 5 | 5 | 100.00 | 76.00 | 914 | 639 | 24.00 | 0 | 24.00 |
| 5 | 6 | 100.00 | 75.75 | 1026 | 744 | 24.25 | 0 | 24.25 |

## Answering undetermined records by posterior threshold

| threshold | our cases: answered % | wrong % | official worlds: answered % | wrong % |
|---|---|---|---|---|
| 0.5 | 100.00 | 2.55 | 100.00 | 6.27 |
| 0.6 | 97.07 | 1.44 | 94.60 | 4.05 |
| 0.7 | 96.18 | 1.19 | 90.42 | 2.89 |
| 0.8 | 94.01 | 0.81 | 84.15 | 2.28 |
| 0.9 | 90.45 | 0.14 | 79.62 | 1.97 |
| 0.95 | 88.54 | 0.00 | 76.31 | 1.37 |
| 0.99 | 70.06 | 0.00 | 60.80 | 0.29 |

## Tracing CPU ms by number of claims

| tracer | 200 | 500 | 1000 | 2000 | 5000 |
|---|---|---|---|---|---|
| counts | 0.10 | 0.50 | 1.70 | 6.43 | 29.45 |
| counts-sets | 0.08 | 0.38 | 0.99 | 2.83 | 8.83 |
| table | 0.06 | 0.32 | 1.54 | 7.11 | 34.15 |
| symbolic | 0.08 | 0.37 | 1.65 | 6.48 | 34.26 |
| graph | 0.09 | 0.60 | 3.02 | 14.44 | 75.44 |
| rhizome | 0.34 | 0.99 | 3.56 | 13.85 | 66.22 |

## Group B's search with its fault bound set to k: units, and what the conflict bound saves

| k | flat | own bound (reorder) | conflict bound | conflict bound saves over reorder % |
|---|---|---|---|---|
| 0 | 4,007.50 | 4,150.50 | 3,432.00 | 19.54 |
| 1 | 7,495.50 | 7,731.00 | 6,520.50 | 21.34 |
| 2 | 10,732.50 | 10,915.50 | 10,032.50 | 14.47 |
| 3 | 13,841.50 | 14,029.00 | 12,902.50 | 10.03 |
| 4 | 16,949.00 | 17,198.00 | 16,402.00 | 6.78 |

## One law growing to n records: CPU ms per event

| system | n = 10 | n = 20 | n = 40 | n = 80 | n = 160 |
|---|---|---|---|---|---|
| counts | 0.071 | 0.035 | 0.023 | 0.013 | 0.009 |
| ledger | 0.278 | 0.163 | 0.077 | 0.055 | 0.028 |
| view | 0.404 | 0.337 | 0.317 | 0.283 | 0.272 |
| live | 0.337 | 0.204 | 0.181 | 0.192 | 0.178 |
| recompute | 1.564 | 1.310 | 1.305 | 1.838 | 1.514 |

## One law growing to n records: traced KiB held

| system | n = 10 | n = 20 | n = 40 | n = 80 | n = 160 |
|---|---|---|---|---|---|
| counts | 45 | 53 | 70 | 75 | 98 |
| ledger | 225 | 252 | 240 | 317 | 282 |
| view | 311 | 489 | 879 | 1,665 | 3,160 |
| live | 22 | 22 | 26 | 90 | 53 |
| recompute | 22 | 22 | 26 | 90 | 53 |

## Hypothesis space enlarged: CPU ms per law, indexes included

| times | one-input rules | counts | consensus |
|---|---|---|---|
| 1 | 7067 | 0.30 | 0.60 |
| 2 | 13714 | 0.47 | 0.81 |
| 4 | 27008 | 0.74 | 1.20 |
| 8 | 53596 | 1.34 | 2.05 |
| 16 | 106772 | 2.47 | 3.81 |
| 32 | 213124 | 5.01 | 7.69 |
| 64 | 425828 | 9.65 | 14.95 |
