<!-- Written by lab.analyze. Do not edit by hand. -->
40 worlds. Totals are pooled over worlds.

## Hypotheses

| # | Held | Evidence |
|---|---|---|
| A1 | yes | {"conflict F1, table/clash/flat and rhizome": {"5": [1.0, 0.9457], "2": [0.9457, 0.609], "1": [0.7268, 0.3649]}} |
| A2 | **no** | {"rules, cheap and clash": {"5": [1.0, 1.0], "2": [0.9844, 0.9844], "1": [0.575, 0.5219]}} |
| A3 | **no** | {"conflict F1 at 2 percent, clash and cheap": [0.9913, 0.9913]} |
| A4 | yes | {"early / table": {"ratio": 0.7623, "low": 0.7467, "high": 0.7785}} |
| A5 | yes | {"constraint / reorder": {"ratio": 0.7552, "low": 0.723, "high": 0.7871}, "constraint / flat": {"ratio": 0.7607, "low": 0.726, "high": 0.7949}} |
| A6 | yes | {"constraint / reorder": {"ratio": 0.8424, "low": 0.8226, "high": 0.8618}, "constraint / flat": {"ratio": 0.8592, "low": 0.8405, "high": 0.8778}} |
| B1 | yes | {"view / recompute": {"ratio": 0.2415, "low": 0.2372, "high": 0.246}} |
| B2 | yes | {"ledger / view": {"ratio": 0.4219, "low": 0.4098, "high": 0.4338}} |
| B3 | yes | {"ledger / live": {"ratio": 0.5832, "low": 0.5595, "high": 0.6082}} |
| B4 | yes | {"cpu, ledger / recompute": {"ratio": 0.3942, "low": 0.3691, "high": 0.4216}, "cpu, ledger / live": {"ratio": 0.6124, "low": 0.5784, "high": 0.6522}, "cpu, ledger / view": {"ratio": 0.8515, "low": 0.8284, "high": 0.8809}} |
| C1 | yes | {"share": 0.2626} |
| C2 | yes | {"share": 0.8487} |

## Gates

| Mechanism | Passes | Candidate | Rival | Units / rival | CPU / rival | Units / ablation |
|---|---|---|---|---|---|---|
| conflict as a constraint | yes | early/id/constraint+spread | early/id/flat+spread | {'ratio': 0.8552, 'low': 0.8369, 'high': 0.8735} | 0.9067 | 0.8297 |
| ledger, stream only | yes | ledger | live | {'ratio': 0.5832, 'low': 0.5595, 'high': 0.6082} | 0.6124 | 0.5832 |
| ledger, stream and audit | yes | ledger | view | {'ratio': 0.4912, 'low': 0.4782, 'high': 0.5041} | 0.8515 | 0.1493 |

## Study A, 100 percent inference allowance

| Core / order / bound | Rules | Conflict F1 | Record labels | Tracing | Claim labels | Inference | Traversal |
|---|---|---|---|---|---|---|---|
| early/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/cheap/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 13607 |
| early/cheap/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/clash/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 18170 |
| early/clash/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 371810 | 18170 |
| early/id/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 13607 |
| early/id/flat+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 434782 | 13607 |
| early/id/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/id/reorder+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 448128 | 18170 |
| graph/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1036679 | 18170 |
| graph/cheap/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1362819 | 13607 |
| graph/cheap/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1372799 | 18170 |
| graph/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1036679 | 18170 |
| graph/clash/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1362819 | 18170 |
| graph/clash/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1372799 | 18170 |
| graph/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1036679 | 18170 |
| graph/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1009804 | 18170 |
| graph/id/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1362819 | 13607 |
| graph/id/flat+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1342773 | 13607 |
| graph/id/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1372799 | 18170 |
| graph/id/reorder+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1364786 | 18170 |
| published:graph | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1362819 | 13607 |
| published:graph_degree | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1381268 | 24104 |
| published:rhizome | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1340004 | 24104 |
| published:rhizome_shuffled | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1359203 | 24104 |
| published:symbolic | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1150871 | 11627 |
| published:table | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/cheap/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/cheap/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/clash/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 18170 |
| table/clash/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 526132 | 18170 |
| table/id/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/id/flat+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 597368 | 13607 |
| table/id/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/id/reorder+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 601724 | 18170 |

## Study A, 5 percent inference allowance

| Core / order / bound | Rules | Conflict F1 | Record labels | Tracing | Claim labels | Inference | Traversal |
|---|---|---|---|---|---|---|---|
| early/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/cheap/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 13607 |
| early/cheap/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/clash/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 18170 |
| early/clash/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 371810 | 18170 |
| early/id/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 460160 | 13607 |
| early/id/flat+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 434782 | 13607 |
| early/id/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 469349 | 18170 |
| early/id/reorder+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 448128 | 18170 |
| graph/cheap/constraint | 0.9875 | 0.9978 | 0.9758 | 1.0 | 0.9714 | 1017587 | 18170 |
| graph/cheap/flat | 0.9219 | 0.9528 | 0.8466 | 1.0 | 0.753 | 1214945 | 13607 |
| graph/cheap/reorder | 0.9187 | 0.9433 | 0.825 | 1.0 | 0.7244 | 1210261 | 18170 |
| graph/clash/constraint | 0.9844 | 0.9957 | 0.9712 | 1.0 | 0.9482 | 1017587 | 18170 |
| graph/clash/flat | 0.8906 | 0.9758 | 0.8618 | 1.0 | 0.7911 | 1214945 | 18170 |
| graph/clash/reorder | 0.8812 | 0.9667 | 0.8397 | 1.0 | 0.7554 | 1210261 | 18170 |
| graph/id/constraint | 0.9781 | 0.9892 | 0.9671 | 1.0 | 0.9387 | 1017587 | 18170 |
| graph/id/constraint+spread | 0.9781 | 0.9892 | 0.9794 | 1.0 | 0.953 | 998574 | 18170 |
| graph/id/flat | 0.8812 | 0.9287 | 0.8492 | 1.0 | 0.7583 | 1214945 | 13607 |
| graph/id/flat+spread | 0.8844 | 0.9361 | 0.8618 | 1.0 | 0.7726 | 1214065 | 13607 |
| graph/id/reorder | 0.8656 | 0.9163 | 0.8266 | 1.0 | 0.7387 | 1210261 | 18170 |
| graph/id/reorder+spread | 0.8656 | 0.9188 | 0.8345 | 1.0 | 0.7405 | 1219800 | 18170 |
| published:graph | 0.8812 | 0.9287 | 0.8492 | 1.0 | 0.7583 | 1214945 | 13607 |
| published:graph_degree | 0.8844 | 0.9061 | 0.8682 | 1.0 | 0.7893 | 1213172 | 24104 |
| published:rhizome | 0.8938 | 0.9457 | 0.888 | 1.0 | 0.8214 | 1198722 | 24104 |
| published:rhizome_shuffled | 0.9031 | 0.9287 | 0.8916 | 1.0 | 0.803 | 1203109 | 24104 |
| published:symbolic | 0.9125 | 0.9433 | 0.8977 | 1.0 | 0.8625 | 1077031 | 11627 |
| published:table | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/cheap/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/cheap/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/clash/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 18170 |
| table/clash/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 534062 | 18170 |
| table/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 526132 | 18170 |
| table/id/flat | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 603672 | 13607 |
| table/id/flat+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 597368 | 13607 |
| table/id/reorder | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 605321 | 18170 |
| table/id/reorder+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 601724 | 18170 |

## Study A, 2 percent inference allowance

| Core / order / bound | Rules | Conflict F1 | Record labels | Tracing | Claim labels | Inference | Traversal |
|---|---|---|---|---|---|---|---|
| early/cheap/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/cheap/flat | 0.9844 | 0.9913 | 0.9627 | 1.0 | 0.9232 | 457144 | 13607 |
| early/cheap/reorder | 0.9844 | 0.9935 | 0.9635 | 1.0 | 0.9244 | 464699 | 18170 |
| early/clash/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/clash/flat | 0.9844 | 0.9913 | 0.9805 | 1.0 | 0.9536 | 457144 | 18170 |
| early/clash/reorder | 0.9781 | 0.9913 | 0.9764 | 1.0 | 0.95 | 464699 | 18170 |
| early/id/constraint | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 395377 | 18170 |
| early/id/constraint+spread | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 371810 | 18170 |
| early/id/flat | 0.9781 | 0.9847 | 0.9766 | 1.0 | 0.953 | 457144 | 13607 |
| early/id/flat+spread | 0.9969 | 0.9957 | 0.9979 | 1.0 | 0.9935 | 434624 | 13607 |
| early/id/reorder | 0.9781 | 0.987 | 0.9748 | 1.0 | 0.9494 | 464699 | 18170 |
| early/id/reorder+spread | 0.9938 | 0.9935 | 0.9913 | 1.0 | 0.9851 | 447480 | 18170 |
| graph/cheap/constraint | 0.5656 | 0.7573 | 0.4412 | 1.0 | 0.2786 | 504224 | 18170 |
| graph/cheap/flat | 0.4531 | 0.6254 | 0.3299 | 1.0 | 0.1982 | 504224 | 13607 |
| graph/cheap/reorder | 0.4406 | 0.6172 | 0.3214 | 1.0 | 0.1946 | 504224 | 18170 |
| graph/clash/constraint | 0.5719 | 0.8744 | 0.5414 | 1.0 | 0.419 | 504224 | 18170 |
| graph/clash/flat | 0.3531 | 0.6799 | 0.3181 | 1.0 | 0.2327 | 504224 | 18170 |
| graph/clash/reorder | 0.3688 | 0.6873 | 0.324 | 1.0 | 0.2286 | 504224 | 18170 |
| graph/id/constraint | 0.4656 | 0.6609 | 0.4234 | 1.0 | 0.2774 | 504224 | 18170 |
| graph/id/constraint+spread | 0.4969 | 0.6724 | 0.4468 | 1.0 | 0.297 | 504224 | 18170 |
| graph/id/flat | 0.3688 | 0.5159 | 0.3299 | 1.0 | 0.1982 | 504224 | 13607 |
| graph/id/flat+spread | 0.3688 | 0.5253 | 0.3358 | 1.0 | 0.2018 | 504224 | 13607 |
| graph/id/reorder | 0.3656 | 0.5064 | 0.323 | 1.0 | 0.1881 | 504224 | 18170 |
| graph/id/reorder+spread | 0.3625 | 0.5016 | 0.3181 | 1.0 | 0.1845 | 504224 | 18170 |
| published:graph | 0.3688 | 0.5159 | 0.3299 | 1.0 | 0.1982 | 504224 | 13607 |
| published:graph_degree | 0.3344 | 0.3986 | 0.3505 | 1.0 | 0.1952 | 504224 | 24104 |
| published:rhizome | 0.3688 | 0.609 | 0.3641 | 1.0 | 0.2464 | 504224 | 24104 |
| published:rhizome_shuffled | 0.3531 | 0.431 | 0.3533 | 1.0 | 0.2065 | 504224 | 24104 |
| published:symbolic | 0.4656 | 0.6006 | 0.4214 | 1.0 | 0.2899 | 501850 | 11627 |
| published:table | 0.7969 | 0.8717 | 0.7572 | 1.0 | 0.5988 | 503793 | 13607 |
| table/cheap/constraint | 0.9281 | 0.9598 | 0.878 | 1.0 | 0.7827 | 495083 | 18170 |
| table/cheap/flat | 0.8562 | 0.9213 | 0.7641 | 1.0 | 0.6185 | 503793 | 13607 |
| table/cheap/reorder | 0.85 | 0.9213 | 0.7721 | 1.0 | 0.622 | 503320 | 18170 |
| table/clash/constraint | 0.9156 | 0.9825 | 0.8913 | 1.0 | 0.8179 | 495083 | 18170 |
| table/clash/flat | 0.7937 | 0.9457 | 0.7667 | 1.0 | 0.6393 | 503793 | 18170 |
| table/clash/reorder | 0.7875 | 0.9409 | 0.7621 | 1.0 | 0.6411 | 503320 | 18170 |
| table/id/constraint | 0.9 | 0.9433 | 0.8772 | 1.0 | 0.781 | 495083 | 18170 |
| table/id/constraint+spread | 0.9094 | 0.9528 | 0.8872 | 1.0 | 0.7946 | 491875 | 18170 |
| table/id/flat | 0.7969 | 0.8717 | 0.7572 | 1.0 | 0.5988 | 503793 | 13607 |
| table/id/flat+spread | 0.8156 | 0.8878 | 0.7788 | 1.0 | 0.6161 | 503706 | 13607 |
| table/id/reorder | 0.8 | 0.8717 | 0.7544 | 1.0 | 0.5881 | 503320 | 18170 |
| table/id/reorder+spread | 0.8063 | 0.8852 | 0.7698 | 1.0 | 0.6083 | 503303 | 18170 |

## Study A, 1 percent inference allowance

| Core / order / bound | Rules | Conflict F1 | Record labels | Tracing | Claim labels | Inference | Traversal |
|---|---|---|---|---|---|---|---|
| early/cheap/constraint | 0.6656 | 0.8203 | 0.5483 | 1.0 | 0.3679 | 252102 | 18170 |
| early/cheap/flat | 0.575 | 0.7507 | 0.4473 | 1.0 | 0.2887 | 252102 | 13607 |
| early/cheap/reorder | 0.5687 | 0.7439 | 0.4345 | 1.0 | 0.2774 | 252102 | 18170 |
| early/clash/constraint | 0.6719 | 0.9163 | 0.6339 | 1.0 | 0.4982 | 252102 | 18170 |
| early/clash/flat | 0.5219 | 0.8321 | 0.4954 | 1.0 | 0.378 | 252102 | 18170 |
| early/clash/reorder | 0.5094 | 0.8173 | 0.4815 | 1.0 | 0.3643 | 252102 | 18170 |
| early/id/constraint | 0.5969 | 0.7606 | 0.5622 | 1.0 | 0.4042 | 252102 | 18170 |
| early/id/constraint+spread | 0.6438 | 0.7927 | 0.6038 | 1.0 | 0.4506 | 252102 | 18170 |
| early/id/flat | 0.5031 | 0.6532 | 0.4658 | 1.0 | 0.3042 | 252102 | 13607 |
| early/id/flat+spread | 0.5312 | 0.6799 | 0.5062 | 1.0 | 0.3506 | 252102 | 13607 |
| early/id/reorder | 0.5031 | 0.6374 | 0.4615 | 1.0 | 0.3018 | 252102 | 18170 |
| early/id/reorder+spread | 0.5188 | 0.6609 | 0.4931 | 1.0 | 0.3357 | 252102 | 18170 |
| graph/cheap/constraint | 0.35 | 0.53 | 0.2372 | 1.0 | 0.1399 | 252102 | 18170 |
| graph/cheap/flat | 0.2562 | 0.4041 | 0.168 | 1.0 | 0.0982 | 252102 | 13607 |
| graph/cheap/reorder | 0.2437 | 0.3649 | 0.156 | 1.0 | 0.0833 | 252102 | 18170 |
| graph/clash/constraint | 0.3438 | 0.6799 | 0.3199 | 1.0 | 0.2143 | 252102 | 18170 |
| graph/clash/flat | 0.1812 | 0.3819 | 0.1475 | 1.0 | 0.1 | 252102 | 18170 |
| graph/clash/reorder | 0.1906 | 0.3986 | 0.1539 | 1.0 | 0.1065 | 252102 | 18170 |
| graph/id/constraint | 0.2469 | 0.3875 | 0.2038 | 1.0 | 0.1214 | 252102 | 18170 |
| graph/id/constraint+spread | 0.2531 | 0.3986 | 0.2109 | 1.0 | 0.1202 | 252102 | 18170 |
| graph/id/flat | 0.1969 | 0.2547 | 0.1367 | 1.0 | 0.0827 | 252102 | 13607 |
| graph/id/flat+spread | 0.1938 | 0.2612 | 0.1418 | 1.0 | 0.0833 | 252102 | 13607 |
| graph/id/reorder | 0.1875 | 0.2348 | 0.1318 | 1.0 | 0.0744 | 252102 | 18170 |
| graph/id/reorder+spread | 0.1906 | 0.2481 | 0.1398 | 1.0 | 0.075 | 252102 | 18170 |
| published:graph | 0.1969 | 0.2547 | 0.1367 | 1.0 | 0.0827 | 252102 | 13607 |
| published:graph_degree | 0.1719 | 0.2077 | 0.1521 | 1.0 | 0.0821 | 252102 | 24104 |
| published:rhizome | 0.1969 | 0.3649 | 0.1683 | 1.0 | 0.1149 | 252102 | 24104 |
| published:rhizome_shuffled | 0.1938 | 0.2281 | 0.1534 | 1.0 | 0.0929 | 252102 | 24104 |
| published:symbolic | 0.25 | 0.3297 | 0.2043 | 1.0 | 0.1185 | 252102 | 11627 |
| published:table | 0.4 | 0.5437 | 0.3587 | 1.0 | 0.2113 | 252102 | 13607 |
| table/cheap/constraint | 0.5312 | 0.7302 | 0.4101 | 1.0 | 0.2512 | 252102 | 18170 |
| table/cheap/flat | 0.4906 | 0.6836 | 0.3582 | 1.0 | 0.2161 | 252102 | 13607 |
| table/cheap/reorder | 0.4813 | 0.6761 | 0.3523 | 1.0 | 0.2113 | 252102 | 18170 |
| table/clash/constraint | 0.4875 | 0.8173 | 0.4602 | 1.0 | 0.344 | 252102 | 18170 |
| table/clash/flat | 0.3719 | 0.7268 | 0.3584 | 1.0 | 0.2655 | 252102 | 18170 |
| table/clash/reorder | 0.3812 | 0.7371 | 0.3641 | 1.0 | 0.278 | 252102 | 18170 |
| table/id/constraint | 0.4562 | 0.6006 | 0.4031 | 1.0 | 0.256 | 252102 | 18170 |
| table/id/constraint+spread | 0.4656 | 0.6006 | 0.4044 | 1.0 | 0.256 | 252102 | 18170 |
| table/id/flat | 0.4 | 0.5437 | 0.3587 | 1.0 | 0.2113 | 252102 | 13607 |
| table/id/flat+spread | 0.4 | 0.5483 | 0.3631 | 1.0 | 0.2238 | 252102 | 13607 |
| table/id/reorder | 0.3937 | 0.5483 | 0.3566 | 1.0 | 0.2143 | 252102 | 18170 |
| table/id/reorder+spread | 0.4 | 0.5573 | 0.3674 | 1.0 | 0.2327 | 252102 | 18170 |

## Study B

| Retraction | System | Stream | Stream and audit | Peak cells in one law |
|---|---|---|---|---|
| 0% | recompute | 4659212 | 8405015 | 0 |
| 0% | live | 456728 | 4202531 | 1845 |
| 0% | view | 1207080 | 1207080 | 6156 |
| 0% | ledger | 456728 | 549854 | 3133 |
| 10% | recompute | 4998366 | 8095536 | 0 |
| 10% | live | 873239 | 3970409 | 2040 |
| 10% | view | 1207080 | 1207080 | 6156 |
| 10% | ledger | 509256 | 592921 | 2903 |
| 30% | recompute | 5639910 | 7707260 | 0 |
| 30% | live | 1627866 | 3695216 | 1708 |
| 30% | view | 1207080 | 1207080 | 5814 |
| 30% | ledger | 623258 | 687786 | 2756 |

| Retraction | audits | events | load_bearing | reopened | resurrecting | retractions |
|---|---|---|---|---|---|---|
| 0% | 3892 | 3892 | 386 | 0 | 0 | 0 |
| 10% | 3587 | 4197 | 316 | 19 | 185 | 305 |
| 30% | 3012 | 4772 | 285 | 35 | 648 | 880 |

## Study C

| Retraction | events | flat_right_while_silent | flat_wrong | plural_silent | plural_wrong | flat_wrong share | plural_silent share | flat_right_while_silent share | flat right, given silence |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 2932 | 1584 | 794 | 2378 | 0 | 0.2708 | 0.8111 | 0.5402 | 0.6661 |
| 10% | 3199 | 1875 | 840 | 2715 | 0 | 0.2626 | 0.8487 | 0.5861 | 0.6906 |
| 30% | 3664 | 2120 | 1185 | 3305 | 0 | 0.3234 | 0.902 | 0.5786 | 0.6415 |

## CPU

| Job | ms |
|---|---|
| a|early/id/constraint | 746.1 |
| a|early/id/constraint+spread | 709.0 |
| a|early/id/flat | 836.6 |
| a|early/id/flat+spread | 782.0 |
| a|early/id/reorder | 828.5 |
| a|early/id/reorder+spread | 814.4 |
| a|graph/id/constraint | 544.2 |
| a|graph/id/constraint+spread | 553.4 |
| a|graph/id/flat | 706.8 |
| a|graph/id/flat+spread | 714.7 |
| a|graph/id/reorder | 714.1 |
| a|graph/id/reorder+spread | 720.6 |
| a|table/id/constraint | 734.0 |
| a|table/id/constraint+spread | 752.0 |
| a|table/id/flat | 821.5 |
| a|table/id/flat+spread | 805.8 |
| a|table/id/reorder | 814.7 |
| a|table/id/reorder+spread | 816.1 |
| b-without-reports|ledger | 1291.9 |
| b-without-reports|live | 5372.7 |
| b-without-reports|recompute | 10637.9 |
| b-without-reports|view | 2373.2 |
| b|ledger | 6208.9 |
| b|live | 10138.4 |
| b|recompute | 15750.5 |
| b|view | 7292.0 |
