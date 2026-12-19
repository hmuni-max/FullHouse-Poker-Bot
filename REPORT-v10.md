# V10 · Defending against postflop overbets

Two of eight new attackers beat V9 on fresh deals. **V10 turned both losses into wins**, then repeated that result on independent deals. It finished ahead against every opponent on the ten-opponent heads-up ladder and against all 27 trained adversaries.

![Two losses reversed on fresh deals, with 95% confidence intervals](guard-summary.svg)

## Did V9’s more aggressive strategy cause the losses?

V8 and V9 share the same blueprint and solver. V9 adds a response to frequent opening raises and loose calls. I turned off that adjustment and replayed V8 on the same 100,000 duplicate pairs per new adversary.

* Against v9-response-2 every duplicate score was identical. Both bots lost 10.91 bb/100.
* Against v9-response-5 V8 lost 39.53 and V9 lost 40.39. The estimated effect of the adjustment was −0.86 bb/100 with a 95% interval of [−2.54, 0.81].
* Three adversaries gave V9 a clear advantage over V8. None showed a clear loss attributable to the adjustment. These opponents leave other possible attacks untested.

The [matched comparison](guard-ablation.csv) reports net bb/100 from the bot’s perspective. All differences use the underlying unrounded scores.

| Opponent | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|
| v9-response-0 | 27.66 | 27.64 [22.26, 33.03] | −0.02 [−0.05, 0.02] |
| v9-response-1 | 40.50 | 40.19 [34.23, 46.15] | −0.31 [−1.37, 0.75] |
| v9-response-2 | −10.91 | −10.91 [−16.44, −5.39] | 0.00 [0.00, 0.00] |
| v9-response-3 | 12.82 | 61.38 [54.01, 68.76] | 48.56 [38.98, 58.14] |
| v9-response-4 | −47.85 | 44.04 [36.42, 51.65] | 91.89 [82.59, 101.18] |
| v9-response-5 | −39.53 | −40.39 [−47.62, −33.16] | −0.86 [−2.54, 0.81] |
| v9-response-6 | 35.69 | 36.17 [29.08, 43.25] | 0.48 [−6.49, 7.45] |
| v9-response-7 | 20.73 | 38.55 [33.61, 43.48] | 17.82 [12.70, 22.93] |

## What changed

The base postflop value bet was 26% of the remaining stack for v9-response-5 and 33% for v9-response-2. The attackers varied that size with hand strength, session progress and random noise. Those amounts can be several times the pot. The prior large-bet defense gave them less weight than bets close to all-in. V10 keeps V9’s preflop and near-all-in decisions and adds a postflop response based on both pot size and remaining stack.

The bot counts repeated overbets, their concentration in the middle of the sizing range and how often the opponent has opportunities to make them. It backs off if that action becomes too common or the opponent makes many preflop overbets. The decision uses public actions and the bot’s own cards. It has no opponent identity input.

In the [development replay](guard-decisions.csv) I counted bets of at least 1.5 pots that committed 19–40% of the remaining stack. I checked all 40,000 duplicate scores against the saved run. Decision counts differ because earlier decisions change which situations recur.

| Opponent | Version | Folds | Calls | Raises | Fold rate |
|---|---|---:|---:|---:|---:|
| v9-response-5 | V9 | 1,283 | 197 | 373 | 69.24% |
| v9-response-5 | V10 | 1,722 | 71 | 47 | 93.59% |
| v9-response-2 | V9 | 833 | 93 | 203 | 73.78% |
| v9-response-2 | V10 | 1,057 | 39 | 42 | 92.88% |

The [initial diagnostic](guard-diagnostic.csv) used 15,000 duplicate pairs per policy and attack. The [final pilot](guard-dev.csv) used 10,000 per matchup. The pilot gain was 88.70 bb/100 against response 5 and 34.89 against response 2. These data informed development. The tables below use separate deals after the policy was frozen.

## Full ladder

Each row of the [ladder](guard-ladder.csv) uses 100,000 duplicate pairs per policy. The largest gain was against Blocker, at 17.48 bb/100. The estimated gain against the adaptive bandit is uncertain. V9 and V10 matched on every pair against the other eight opponents.

| Opponent | Blueprint | Solve | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 609.54 | 503.16 | 886.65 | 886.65 [862.73, 910.57] | 0.00 [0.00, 0.00] |
| Always-call | 510.78 | 1370.58 | 1829.71 | 1829.71 [1812.85, 1846.57] | 0.00 [0.00, 0.00] |
| Always-raise | 413.91 | 622.05 | 1090.87 | 1090.87 [1071.03, 1110.70] | 0.00 [0.00, 0.00] |
| TAG | −99.34 | 6.04 | 52.07 | 52.07 [46.28, 57.86] | 0.00 [0.00, 0.00] |
| Equity | −101.65 | 70.61 | 206.81 | 206.81 [197.25, 216.37] | 0.00 [0.00, 0.00] |
| Tracker | −138.22 | 80.10 | 173.01 | 173.01 [164.62, 181.40] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −95.22 | 54.10 | 108.16 | 109.57 [101.85, 117.28] | 1.41 [−4.38, 7.20] |
| Blocker | −90.86 | −5.83 | 30.17 | 47.64 [39.76, 55.53] | 17.48 [13.87, 21.08] |
| Switchback | −10.33 | 90.00 | 134.82 | 134.82 [127.20, 142.44] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −97.83 | −2.56 | 113.64 | 113.64 [106.97, 120.30] | 0.00 [0.00, 0.00] |

## Adversarial search

All eight cross-entropy searches played the full fixed-work V9 solver with live updates. Three used 23 parameters. Five used 32, including early cheap opening and calling, later bluff raises, and shifts in strength thresholds. Each fit ran eight rounds of 20 candidates on 500 duplicate pairs per candidate. Each round kept four elites. Each fit evaluated 17 archived candidates on 4,000 separate validation pairs. Training used 1,280,000 hands and validation used 1,088,000. All eight selected policies differed from their starting points.

The [attack panel](guard-attacks.csv) tests the eight winners and 19 earlier opponents on 100,000 duplicate pairs each. Every V10 return has a positive pointwise 95% lower bound. The largest estimated decrease versus V9 was 0.06 bb/100 against v7-response-0, with an interval for the change of [−0.35, 0.23]. Only one pair score changed against variable-0.

| Opponent | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|
| v9-response-0 | 27.64 | 27.64 [22.26, 33.03] | 0.00 [0.00, 0.00] |
| v9-response-1 | 40.19 | 40.19 [34.23, 46.15] | 0.00 [0.00, 0.00] |
| v9-response-2 | −10.91 | 22.85 [17.79, 27.90] | 33.76 [28.73, 38.79] |
| v9-response-3 | 61.38 | 61.36 [53.98, 68.73] | −0.03 [−0.20, 0.15] |
| v9-response-4 | 44.04 | 44.04 [36.42, 51.65] | 0.00 [0.00, 0.00] |
| v9-response-5 | −40.39 | 44.97 [39.38, 50.56] | 85.36 [79.43, 91.29] |
| v9-response-6 | 36.17 | 36.17 [29.08, 43.25] | 0.00 [0.00, 0.00] |
| v9-response-7 | 38.55 | 42.99 [38.24, 47.75] | 4.45 [1.06, 7.84] |
| v7-response-1 | 111.09 | 111.09 [103.93, 118.26] | 0.00 [0.00, 0.00] |
| variable-0 | 75.47 | 75.45 [70.43, 80.47] | −0.02 [−0.06, 0.02] |
| v8-response-0 | 98.06 | 98.06 [91.92, 104.21] | 0.00 [0.00, 0.00] |
| v8-response-1 | 64.74 | 64.74 [58.24, 71.25] | 0.00 [0.00, 0.00] |
| v8-response-2 | 42.47 | 42.44 [36.85, 48.04] | −0.03 [−1.29, 1.24] |
| v8-response-3 | 112.39 | 112.39 [104.57, 120.21] | 0.00 [0.00, 0.00] |
| v8-response-4 | 27.90 | 34.71 [28.24, 41.19] | 6.82 [2.70, 10.94] |
| v7-response-0 | 67.75 | 67.69 [61.53, 73.85] | −0.06 [−0.35, 0.23] |
| v7-response-2 | 94.24 | 94.24 [90.71, 97.78] | 0.00 [0.00, 0.00] |
| v7-alternate-2 | 122.63 | 123.37 [119.23, 127.51] | 0.74 [−0.24, 1.72] |
| v7-alternate-3 | 79.91 | 79.91 [75.09, 84.73] | 0.00 [0.00, 0.00] |
| variable-1 | 83.81 | 83.81 [77.21, 90.41] | 0.00 [0.00, 0.00] |
| variable-2 | 13.41 | 32.04 [27.04, 37.03] | 18.62 [14.59, 22.66] |
| trained-4-0 | 27.79 | 28.60 [23.18, 34.02] | 0.80 [−1.73, 3.34] |
| trained-4-1 | 98.30 | 98.30 [92.36, 104.25] | 0.00 [0.00, 0.00] |
| trained-4-2 | 50.74 | 50.84 [44.26, 57.43] | 0.11 [−0.12, 0.33] |
| trained-5-0 | 55.78 | 55.78 [50.43, 61.12] | 0.00 [0.00, 0.00] |
| trained-5-1 | 118.35 | 118.35 [112.14, 124.56] | 0.00 [0.00, 0.00] |
| trained-5-2 | 102.00 | 102.00 [97.46, 106.54] | 0.00 [0.00, 0.00] |

## Independent replication

The [repeat test](guard-replication.csv) used both opponents with positive validation profits plus three earlier priorities. Each faced both versions on a further 100,000 duplicate pairs per policy. The independent test confirmed both recoveries. On this set all three historical opponents produced identical pair scores for both versions.

| Opponent | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|
| v9-response-2 | −10.63 | 23.65 [18.59, 28.71] | 34.28 [29.51, 39.04] |
| v9-response-5 | −39.46 | 38.28 [32.56, 43.99] | 77.74 [71.39, 84.09] |
| v7-response-1 | 120.64 | 120.64 [113.25, 128.03] | 0.00 [0.00, 0.00] |
| variable-0 | 68.23 | 68.23 [62.88, 73.59] | 0.00 [0.00, 0.00] |
| v8-response-3 | 122.54 | 122.54 [114.31, 130.77] | 0.00 [0.00, 0.00] |

## Sizing checks

The [sizing sweep](guard-sweep.csv) compares seven fixed fractions of the remaining stack. The [controls](guard-controls.csv) vary how informative sizing is about strength. Each row uses 25,000 pairs per version. Only the 35% bettor produced different scores.

| Opponent | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 39.41 | 110.75 [93.47, 128.02] | 71.34 [60.90, 81.78] |
| 55.0% | 112.11 | 112.11 [98.08, 126.15] | 0.00 [0.00, 0.00] |
| 75.0% | 113.52 | 113.52 [99.45, 127.58] | 0.00 [0.00, 0.00] |
| 90.0% | 113.42 | 113.42 [99.19, 127.65] | 0.00 [0.00, 0.00] |
| 98.0% | 113.32 | 113.32 [99.03, 127.60] | 0.00 [0.00, 0.00] |
| 99.5% | 112.30 | 112.30 [98.10, 126.50] | 0.00 [0.00, 0.00] |
| 100.0% | 111.46 | 111.46 [96.05, 126.87] | 0.00 [0.00, 0.00] |

| Opponent | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|
| inverse | 325.43 | 325.43 [302.71, 348.15] | 0.00 [0.00, 0.00] |
| independent | 824.44 | 824.44 [776.64, 872.23] | 0.00 [0.00, 0.00] |
| positive | 412.00 | 412.00 [387.50, 436.49] | 0.00 [0.00, 0.00] |

## Measurement and limits

The final evaluation used **23.4 million simulated hands**. The ladder used 8 million, attacks 10.8 million, replication 2 million, sizing checks 1 million and the additional V8 replay 1.6 million. The V8 comparison reuses the existing V9 side. This total counts both seats and every policy. Each pair uses the same deck with player identities reversed. Adversaries share a deal stream within the panel, so their results are correlated.

Models update after both legs. Each independent session starts with empty observations and contains 500 pairs. The main tests use 200 sessions and the sizing checks use 50. Pointwise 95% intervals use 1.96 standard errors of session means. The intervals for differences use paired session means. They omit uncertainty from training and multiple comparisons.

All 94 tests passed in 307.04 seconds with a fresh Numba cache. The audits include training winner replays, public observation updates, final-session replays and recalculation of the estimates from saved pair scores. Ruff passed lint and formatting checks on all 102 Python files.

**Remaining risk.** The guard can give a single action up to 97% weight in qualifying spots, beyond the earlier 18% adjustment limit. V10 estimates equity against a random hand and applies heuristic thresholds. A player who selectively adds bluffs at these sizes could exploit the high fold rate. The adversaries trained against V9, and the eight winners were available during development. Fresh deals test transfer to new cards with those policies. They cannot establish the worst-case return against V10, exact exploitability or Nash proximity. Results apply to fixed-work solving with public showdown reveals. Short sessions, incomplete histories and timed solving can behave differently.

See the [README](README.md) for reproduction commands and [V9 report](REPORT-v9.md) for prior results.
