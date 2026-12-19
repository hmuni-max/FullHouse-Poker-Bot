# V9 · Responding to frequent opens and calls

**V9 beat v7-response-1 in two independent tests.** On the first set of deals, it earned 114.95 bb/100 and V8 lost 11.84. The paired gain was 126.79 [116.63, 136.95]. The replication measured a gain of 128.58 [118.25, 138.92]. V9 retained V8’s gains against variable-0, random and the 95% bettor.

![Two sets of matched V8 and V9 results against three adversaries](wide-summary.svg)

## Diagnosis and policy change

In a 12,000-hand diagnostic, v7-response-1 called about three quarters of V8’s smaller opening raises. The preflop shoves it called were costly for V8. The opponent defended too frequently to activate V8’s response to excessive folds.

V9 looks for evidence of frequent ordinary preflop raises and frequent defenses against small raises. Lower Wilson bounds and sample counts determine the weight. The new adjustment is limited to early actions in small pots. It favors pot-sized preflop raises for value and makes small postflop bets with weaker hands when historical folds justify the risk. It operates only when a check is available postflop. Larger commitments still go through the existing defense. The bot uses public history and its own cards. The configuration allows up to 94% of the final action distribution to come from this heuristic, exceeding the older 18% adjustment limit.

On 10,000 development pairs, the paired gain was 128.27 [89.18, 167.36] against v7-response-1. Against button opens of at most 4 bb, V9 used pot-sized re-raises 35.53% of the time compared with 13.35% for V8. The shove rate fell from 8.19% to 0.41%. V8 and V9 recorded the same pilot scores against variable-0, random, near-all-in and TAG. I froze the strategy before adversary training and fresh evaluation.

## Full ladder

The [ladder](wide-ladder.csv) used 100,000 duplicate pairs per opponent and policy. Scores are net bb/100 for the bot. Differences are paired before rounding. V9 earned 33.11 more bb/100 against always-raise. On all nine other ladder opponents, including random and near-all-in, every duplicate pair returned exactly the same score for the two versions. This equality applies to these deals and opponents.

| Opponent | Blueprint | Solve | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 613.01 | 509.55 | 864.65 | 864.65 [839.66, 889.63] | 0.00 [0.00, 0.00] |
| Always-call | 508.93 | 1367.82 | 1825.70 | 1825.70 [1809.44, 1841.96] | 0.00 [0.00, 0.00] |
| Always-raise | 430.78 | 621.21 | 1060.97 | 1094.08 [1073.60, 1114.56] | 33.11 [18.73, 47.49] |
| TAG | −100.52 | 15.89 | 54.96 | 54.96 [48.84, 61.07] | 0.00 [0.00, 0.00] |
| Equity | −91.85 | 68.17 | 213.10 | 213.10 [204.14, 222.06] | 0.00 [0.00, 0.00] |
| Tracker | −131.05 | 82.68 | 163.72 | 163.72 [155.42, 172.02] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −95.08 | 56.50 | 102.48 | 102.48 [95.15, 109.82] | 0.00 [0.00, 0.00] |
| Blocker | −91.42 | −12.07 | 40.03 | 40.03 [31.02, 49.04] | 0.00 [0.00, 0.00] |
| Switchback | −7.54 | 98.64 | 143.20 | 143.20 [135.23, 151.18] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −105.51 | −11.22 | 112.68 | 112.68 [105.00, 120.37] | 0.00 [0.00, 0.00] |

## Adversaries trained against V8

I ran five independent cross-entropy searches against the full V8 fixed-work solver, including its opponent-model updates. Three started from standard policies, one from v7-response-1 and one from variable-0. Each search varied 23 parameters over six generations of 16 candidates with four elites. Training used 480,000 hands in total. Validation compared 13 policies per search on 3,000 distinct pairs per search, for 390,000 hands. Each winner differed from its starting point.

V9 earned positive returns against all 19 policies in the [attack matrix](wide-attacks.csv). Three historical adversaries had small negative point estimates for the change, ranging from −0.07 to −0.01 bb/100. Each of those intervals includes zero. The five new winners appear as v8-response-0 through v8-response-4. The strongest by validation profit, v8-response-3, beat V8 by 31.86 bb/100 on the first test. V9 beat it by 113.30. Each opponent shares the same 100,000 test pairs with the other attackers, so their results are correlated.

| Opponent | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|
| v7-response-1 | −11.84 | 114.95 [107.38, 122.53] | 126.79 [116.63, 136.95] |
| variable-0 | 71.24 | 71.31 [65.82, 76.79] | 0.06 [−0.03, 0.15] |
| v8-response-0 | 16.74 | 98.88 [92.52, 105.24] | 82.14 [74.14, 90.14] |
| v8-response-1 | 17.99 | 69.97 [63.32, 76.62] | 51.98 [45.01, 58.96] |
| v8-response-2 | 40.73 | 40.73 [35.27, 46.19] | 0.00 [0.00, 0.00] |
| v8-response-3 | −31.86 | 113.30 [106.27, 120.34] | 145.16 [135.23, 155.09] |
| v8-response-4 | 4.13 | 35.34 [27.62, 43.06] | 31.21 [23.87, 38.55] |
| v7-response-0 | 55.76 | 56.29 [50.25, 62.33] | 0.53 [−0.50, 1.55] |
| v7-response-2 | 93.25 | 93.25 [89.56, 96.93] | 0.00 [0.00, 0.00] |
| v7-alternate-2 | 121.11 | 121.11 [117.19, 125.02] | 0.00 [0.00, 0.00] |
| v7-alternate-3 | 78.81 | 78.76 [74.16, 83.37] | −0.05 [−0.15, 0.05] |
| variable-1 | 6.35 | 78.85 [72.04, 85.66] | 72.50 [64.92, 80.08] |
| variable-2 | 15.51 | 15.72 [10.61, 20.82] | 0.21 [−0.29, 0.71] |
| trained-4-0 | 22.80 | 29.91 [24.20, 35.61] | 7.10 [1.62, 12.59] |
| trained-4-1 | 97.73 | 97.73 [91.71, 103.75] | 0.01 [−0.55, 0.56] |
| trained-4-2 | 53.39 | 53.32 [46.68, 59.96] | −0.07 [−0.24, 0.10] |
| trained-5-0 | 64.47 | 64.47 [59.19, 69.74] | −0.01 [−0.04, 0.03] |
| trained-5-1 | 14.97 | 116.74 [110.27, 123.21] | 101.77 [94.15, 109.39] |
| trained-5-2 | 101.45 | 101.45 [97.25, 105.64] | 0.00 [0.00, 0.00] |

### Replication on separate deals

I repeated both priority adversaries and the best validation response on a new 100,000 pairs each. Against variable-0 only 28 of 100,000 duplicate scores changed in the first test and six in the replication. Both intervals for the change include zero. See [replication results](wide-replication.csv).

| Opponent | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|
| v7-response-1 | −13.97 | 114.62 [107.18, 122.05] | 128.58 [118.25, 138.92] |
| variable-0 | 64.27 | 64.26 [58.71, 69.81] | −0.01 [−0.02, 0.01] |
| v8-response-3 | −31.28 | 115.02 [106.84, 123.20] | 146.30 [136.88, 155.73] |

On the first v7-response-1 test, V9’s gain over V8 was 41.60 bb/100 in the first 50 pairs per session, 99.10 in pairs 51–150 and 146.88 in the final 350. Both the model’s evidence and the opponent’s behavior change over time. These segments describe the observed sessions.

## Other sizing tests

The [sizing sweep](wide-sweep.csv) changes how much of the remaining stack the opponent commits for value. The [controls](wide-controls.csv) use random action frequencies with different relationships between strength and sizing. Each row uses 25,000 duplicate pairs per version. All 250,000 paired scores matched V8 across the seven sizes and three controls.

| Opponent | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 45.73 | 45.73 [32.54, 58.91] | 0.00 [0.00, 0.00] |
| 55.0% | 116.01 | 116.01 [102.16, 129.85] | 0.00 [0.00, 0.00] |
| 75.0% | 115.74 | 115.74 [102.16, 129.33] | 0.00 [0.00, 0.00] |
| 90.0% | 116.82 | 116.82 [103.45, 130.18] | 0.00 [0.00, 0.00] |
| 98.0% | 117.15 | 117.15 [103.81, 130.49] | 0.00 [0.00, 0.00] |
| 99.5% | 116.14 | 116.14 [103.02, 129.25] | 0.00 [0.00, 0.00] |
| 100.0% | 117.89 | 117.89 [104.32, 131.46] | 0.00 [0.00, 0.00] |

| Opponent | V8 | V9 [95% CI] | V9 − V8 [95% CI] |
|---|---:|---:|---:|
| inverse | 316.79 | 316.79 [293.30, 340.27] | 0.00 [0.00, 0.00] |
| independent | 818.08 | 818.08 [761.07, 875.10] | 0.00 [0.00, 0.00] |
| positive | 407.34 | 407.34 [382.41, 432.26] | 0.00 [0.00, 0.00] |

## Verification and limits

The fresh evaluation covered **17.8 million hands**. The ladder used 8 million hands, the adversaries 7.6 million, replication 1.2 million, the sweep 700,000 and controls 300,000. Both legs used the same cards with seats swapped. Models update only after the second leg. Each 500-pair session begins with empty counters. Pointwise 95% intervals use 1.96 standard errors over independent session means. They condition on the selected policies and omit training uncertainty.

All 85 tests passed in 83.95 seconds. The tests recompute the reported means and confidence intervals from the saved scores, replay the final session of every V9 comparison for each policy, and reproduce each selected adversary’s validation score. Ruff passed lint and formatting checks on 93 Python files.

The measurements apply to fixed-work solving and public showdown reveals. Short matches or selective reveals may give the model less evidence. The searches target V8, so these tests measure transfer to V9. A player adapting to V9’s increased value raising could still exploit it. Exact exploitability is unknown. The [README](README.md) gives reproduction commands and the [V8 report](REPORT-v8.md) describes the original loss.
