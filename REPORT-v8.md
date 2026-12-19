# V8 · Betting smaller against opponents who fold too often

**V8 beat variable-0 on two fresh samples.** It earned 69.86 bb/100 in the first test and 67.91 in the replication. Against random and the 95% value bettor, V8 matched V7’s scores on the same deals. A new response trained against V7 defeated both versions in the replication.

![Matched results against the original and newly trained adversaries](pressure-summary.svg)

## Where the improvement came from

The original adversary often opened small, then folded after a re-raise. In a 12,000-hand diagnostic V7 lost the most after calling from the big blind. The first change applied pressure when the pooled preflop fold rate was high. It cost 14.58 bb/100 against TAG on development deals. I split the statistics between opening bets and later actions. The revised policy gained 63.93 [45.57, 82.28] against variable-0 on 10,000 development pairs and matched V7 against TAG, random and near-all-in. I froze V8 before training the adversaries and scoring the fresh deals.

V8 requires frequent folds in both preflop contexts, using lower Wilson bounds and smooth observation weights. It also looks for regular postflop bets in small pots. Once there is support for the adjustment, V8 can transfer up to 89% of its action probability to the smallest available abstract raise. That exceeds the original 18% exploit cap. Postflop it also requires evidence of folds against small bets, and applies the new adjustment only when checking is legal. Facing a large bet, V8 uses the existing V7 defense. The decision has no opponent name or policy identifier as input.

In the development replay, V7 called 60.08% of button opens to at most 4 bb when playing the big blind. V8 called 15.96%. Its use of the smallest abstract re-raise increased from 0.46% to 74.03%. On the fresh variable-0 test, V8’s paired gain was 5.04 bb/100 over the first 50 pairs per session, 53.74 over pairs 51–150 and 90.13 over the last 350 pairs. These are descriptive time slices of the same matches.

## Full ladder

Each row uses 100,000 duplicate pairs per policy on fresh deals. Values are net bb/100 for the bot. The [ladder CSV](pressure-ladder.csv) contains the intervals for all four policies. Paired changes use unrounded scores.

| Opponent | Blueprint | Solve | V7 | V8 [95% CI] | V8 − V7 [95% CI] |
|---|---:|---:|---:|---:|---:|---:|
| Random | 607.53 | 498.56 | 883.63 | 883.63 [855.72, 911.54] | 0.00 [0.00, 0.00] |
| Always-call | 493.96 | 1352.27 | 1803.34 | 1803.34 [1786.58, 1820.10] | 0.00 [0.00, 0.00] |
| Always-raise | 409.58 | 618.90 | 1049.78 | 1049.78 [1028.70, 1070.86] | 0.00 [0.00, 0.00] |
| TAG | −101.30 | 10.56 | 49.49 | 49.49 [43.74, 55.23] | 0.00 [0.00, 0.00] |
| Equity | −93.81 | 65.20 | 201.81 | 201.81 [192.35, 211.27] | 0.00 [0.00, 0.00] |
| Tracker | −137.18 | 76.34 | 172.10 | 172.10 [163.86, 180.33] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −108.15 | 53.66 | 106.09 | 99.85 [92.63, 107.08] | −6.24 [−13.29, 0.82] |
| Blocker | −84.29 | −3.67 | 42.98 | 42.98 [35.71, 50.24] | 0.00 [0.00, 0.00] |
| Switchback | −21.95 | 88.14 | 140.74 | 136.15 [128.44, 143.87] | −4.59 [−11.96, 2.79] |
| Near-all-in (95%) | −93.28 | −7.36 | 118.42 | 118.42 [111.38, 125.46] | 0.00 [0.00, 0.00] |

The largest ladder decline was against the adaptive bandit at −6.24 bb/100 [−13.29, 0.82]. That interval includes zero. The preflop split preserved performance against TAG, which earned both bots 49.49 bb/100.

## Adversaries trained against V7

Four 23-parameter searches faced the full V7 policy with its opponent updates. Three started from the established initial policies. The fourth started from variable-0. Cross-entropy search used six generations, 16 candidates, four elites and 500 pairs per candidate. Training covered 384,000 hands. The validation stage compared 13 archived candidates per search on 3,000 separate pairs each, for 312,000 validation hands.

The [attack matrix](pressure-attacks.csv) includes nine historical policies and five distinct policies from the new searches. Searches 0 and 1 improved their validation returns. Searches 2 and 3 retained their initial policies, so I also tested their strongest distinct alternatives. Variable-0 won search 3 and appears once. Adversaries share a test stream. The 14 rows are correlated.

| Opponent | V7 | V8 [95% CI] | V8 − V7 [95% CI] |
|---|---:|---:|---:|---:|
| variable-0 | −4.48 | 69.86 [64.79, 74.93] | 74.35 [68.96, 79.73] |
| v7-response-0 | 18.25 | 59.11 [53.37, 64.85] | 40.86 [35.62, 46.11] |
| v7-response-1 | −6.06 | −6.06 [−14.45, 2.33] | 0.00 [0.00, 0.00] |
| v7-response-2 | 42.44 | 94.16 [90.96, 97.36] | 51.72 [48.15, 55.30] |
| v7-alternate-2 | 35.40 | 123.14 [119.38, 126.90] | 87.74 [82.60, 92.88] |
| v7-alternate-3 | −11.20 | 78.93 [73.91, 83.95] | 90.13 [84.63, 95.64] |
| variable-1 | 6.00 | 6.00 [−0.81, 12.80] | 0.00 [0.00, 0.00] |
| variable-2 | 13.07 | 13.32 [7.69, 18.95] | 0.24 [−1.16, 1.65] |
| trained-4-0 | 19.79 | 19.79 [14.40, 25.17] | 0.00 [0.00, 0.00] |
| trained-4-1 | 44.66 | 93.48 [87.66, 99.30] | 48.82 [43.22, 54.43] |
| trained-4-2 | 49.06 | 49.06 [42.94, 55.18] | 0.00 [0.00, 0.00] |
| trained-5-0 | 1.76 | 61.05 [56.40, 65.71] | 59.29 [54.05, 64.54] |
| trained-5-1 | 20.34 | 20.34 [14.82, 25.86] | 0.00 [0.00, 0.00] |
| trained-5-2 | 42.81 | 104.63 [100.06, 109.19] | 61.82 [55.15, 68.49] |

### Independent replication

I retested variable-0 and the highest-scoring validation response on 100,000 additional pairs per matchup. The [replication](pressure-replication.csv) used a separate deal stream.

| Opponent | V7 | V8 [95% CI] | V8 − V7 [95% CI] |
|---|---:|---:|---:|---:|
| variable-0 | −8.87 | 67.91 [62.62, 73.21] | 76.79 [71.32, 82.25] |
| v7-response-1 | −15.04 | −15.04 [−23.32, −6.76] | 0.00 [0.00, 0.00] |

The highest validation scorer, v7-response-1, won 15.04 bb/100 [6.76, 23.32] against both versions. Across the first 20 test sessions it folded to small preflop bets after entering a pot 19.5% of the time, compared with 58.7% for variable-0. V8’s new adjustment stayed inactive against it. This is a profitable response under the test protocol. Exact exploitability remains unknown.

## Additional controls

The [fixed-size sweep](pressure-sweep.csv) changes the fraction committed for value. The [sizing controls](pressure-controls.csv) keep random action frequencies while varying the link between size and hand strength. Each row uses 25,000 pairs per policy.

| Opponent | V7 | V8 [95% CI] | V8 − V7 [95% CI] |
|---|---:|---:|---:|---:|
| 35.0% | 36.82 | 36.82 [21.98, 51.65] | 0.00 [0.00, 0.00] |
| 55.0% | 109.33 | 109.33 [95.20, 123.46] | 0.00 [0.00, 0.00] |
| 75.0% | 111.23 | 111.23 [97.40, 125.06] | 0.00 [0.00, 0.00] |
| 90.0% | 111.08 | 111.08 [97.05, 125.12] | 0.00 [0.00, 0.00] |
| 98.0% | 110.90 | 110.90 [96.94, 124.85] | 0.00 [0.00, 0.00] |
| 99.5% | 110.57 | 110.57 [96.77, 124.38] | 0.00 [0.00, 0.00] |
| 100.0% | 109.10 | 109.10 [95.03, 123.17] | 0.00 [0.00, 0.00] |

| Opponent | V7 | V8 [95% CI] | V8 − V7 [95% CI] |
|---|---:|---:|---:|---:|
| inverse | 310.85 | 310.85 [291.91, 329.79] | 0.00 [0.00, 0.00] |
| independent | 920.65 | 920.65 [872.09, 969.22] | 0.00 [0.00, 0.00] |
| positive | 412.67 | 412.67 [393.18, 432.17] | 0.00 [0.00, 0.00] |

## Method and limitations

The ladder covered 8 million hands, the adversary matrix 5.6 million, replication 800,000, the sizing sweep 700,000 and the controls 300,000. Both versions received identical deals, swapped seats and learned from public actions and revealed showdowns only after both legs finished. Each session began with empty statistics and lasted 500 pairs. Pointwise 95% intervals use 1.96 standard errors across session means, with differences paired before aggregation. They condition on the frozen policies and omit search uncertainty.

All 79 tests passed. The audits replayed search winners and a complete session per policy and matchup, recomputed the reported intervals and checked the observation interface against the training loop. Random, the 95% bettor and all seven fixed sizes had identical duplicate-pair scores for V7 and V8.

The benchmark used fixed-work solving with the existing history checkpoint. The public one-second mode can use more samples. Live results also depend on which showdowns the server reveals and how long the opponent plays. Opponents can change their behavior once V8 starts betting frequently. The new agents targeted V7, so this experiment measures their transfer to V8. The [README](README.md) gives commands and seed configuration. The [V7 report](REPORT-v7.md) describes the previous loss.
