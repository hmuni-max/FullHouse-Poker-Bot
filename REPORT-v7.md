# V7 · When does bet size predict strength?

**V7 recovered the lost profit against random play and retained the defense against the 95% bettor.** Against random, V7 earned 871.03 bb/100. The paired improvement was 486.11 [464.49, 507.73] over V6 and 145.01 [122.09, 167.92] over V5. Against the 95% bettor V7 earned 114.64 [107.15, 122.12]. The difference from V6 was −0.05 [−0.35, 0.25].

![V5 through V7 on matched deals](sizing-summary.svg)

## Full ladder

Each policy played 100,000 duplicate pairs per opponent on fresh deals. All figures below are net bb/100 for the bot. The [complete ladder](sizing-ladder.csv) includes blueprint-only and solver-only controls and all confidence intervals. Paired changes use unrounded scores.

| Opponent | V5 | V6 | V7 [95% CI] | V7 − V6 [95% CI] |
|---|---:|---:|---:|---:|
| Random | 726.03 | 384.92 | 871.03 [848.59, 893.47] | 486.11 [464.49, 507.73] |
| Always-call | 1824.66 | 1824.66 | 1824.66 [1808.96, 1840.37] | 0.00 [0.00, 0.00] |
| Always-raise | 1049.92 | 1004.95 | 1069.27 [1046.84, 1091.69] | 64.32 [48.78, 79.86] |
| TAG | 59.59 | 60.89 | 60.89 [55.87, 65.92] | 0.00 [0.00, 0.00] |
| Equity | 210.74 | 214.52 | 214.52 [205.01, 224.03] | 0.00 [0.00, 0.00] |
| Tracker | 168.92 | 168.68 | 168.68 [160.67, 176.69] | 0.00 [0.00, 0.00] |
| Adaptive bandit | 113.41 | 107.58 | 107.50 [100.38, 114.61] | −0.08 [−0.24, 0.08] |
| Blocker | 26.29 | 35.52 | 35.52 [27.59, 43.46] | 0.00 [0.00, 0.00] |
| Switchback | 135.58 | 135.33 | 134.28 [126.32, 142.24] | −1.05 [−2.28, 0.17] |
| Near-all-in (95%) | −14.23 | 114.68 | 114.64 [107.15, 122.12] | −0.05 [−0.35, 0.25] |

The improvement took time. Against random play, V7’s paired gain over V6 was −0.38 [−1.83, 1.08] in the first 50 pairs of each session and 688.23 [658.12, 718.34] over the final 350. The gain against always-raise was 64.32 [48.78, 79.86]. TAG produced identical results for the two versions.

## Learning from shown cards

V7 records the largest eligible opponent bet on each street as a fraction of available chips above the previous commitment. It requires at least 25 bb available. A public showdown supplies equity labels for those bets. Preflop uses a lookup table. Postflop uses 96 deterministic simulations against a random hand with just the community cards visible on that street. A fold supplies public action statistics only.

The bot fits a linear relationship between size and standardized equity with a separate intercept per street. It discounts sparse, nearly constant, strongly predictive and unusually strong samples. When the evidence supports weak hands and uninformative sizes, the bot estimates whether a re-shove is profitable relative to folding. This calculation uses smoothed fold frequency and broad-range equity. The new adjustment can move up to 92% of the final policy toward a legal shove, beyond the earlier exploit cap. Its weight is heuristic.

## Does the model predict later hands?

Three control opponents share random action frequencies. Their bet sizes vary independently of strength, increase with strength, or decrease with strength. In a separate experiment the model learned from the first 250 pairs of each session. I froze the predictor and scored later revealed bets over the next 250 pairs. Each opponent had 50 fresh sessions. The metric is the reduction in mean squared error relative to predicting the average equity for that street, in squared equity percentage points. Positive values favor using size.

| Opponent | Error reduction [95% CI] |
|---|---:|
| random | −8.73 [−18.78, 1.32] |
| TAG | −10.79 [−21.65, 0.07] |
| near-all-in | 5.33 [3.20, 7.45] |
| inverse | 213.19 [174.50, 251.88] |
| independent | −11.54 [−18.77, −4.30] |
| positive | 167.93 [127.81, 208.05] |

Size improved predictions for the near-all-in opponent and both directional controls. It hurt prediction for the independent control. The intervals for random and TAG include zero. V7 retains the V6 policy when it sees a strong range even if the estimated slope is weak. See [prediction results](sizing-prediction.csv) and [model diagnostics](sizing-models.csv).

### Control games

| Opponent | V6 | V7 [95% CI] | V7 − V6 [95% CI] |
|---|---:|---:|---:|
| inverse | 323.33 | 323.44 [301.66, 345.22] | 0.11 [−4.05, 4.26] |
| independent | 361.99 | 858.96 [796.72, 921.19] | 496.97 [443.13, 550.81] |
| positive | 400.34 | 403.13 [373.69, 432.58] | 2.80 [−3.63, 9.23] |

## Robustness

The [sweep](sizing-sweep.csv) varies the commitment of the original value bettor over 25,000 pairs per size. The [attack matrix](sizing-attacks.csv) replays all nine previously trained adversaries on 100,000 new pairs each. They target V4 through V6, so these results measure transfer to V7.

| Opponent | V6 | V7 [95% CI] | V7 − V6 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 34.47 | 34.62 [19.38, 49.86] | 0.15 [−0.15, 0.46] |
| 55.0% | 113.26 | 113.26 [96.61, 129.90] | 0.00 [0.00, 0.00] |
| 75.0% | 113.20 | 113.20 [96.16, 130.23] | 0.00 [0.00, 0.00] |
| 90.0% | 113.23 | 113.06 [95.84, 130.27] | −0.17 [−0.58, 0.24] |
| 98.0% | 113.37 | 113.37 [96.11, 130.63] | −0.01 [−0.55, 0.54] |
| 99.5% | 113.55 | 113.74 [96.95, 130.52] | 0.19 [−0.45, 0.82] |
| 100.0% | 113.16 | 113.16 [97.75, 128.57] | 0.00 [0.00, 0.00] |

| Opponent | V6 | V7 [95% CI] | V7 − V6 [95% CI] |
|---|---:|---:|---:|
| variable-0 | −8.63 | −9.44 [−15.71, −3.17] | −0.81 [−2.72, 1.10] |
| variable-1 | 15.80 | 15.44 [8.91, 21.97] | −0.36 [−3.95, 3.23] |
| variable-2 | 15.83 | 16.18 [10.21, 22.15] | 0.35 [0.04, 0.66] |
| trained-4-0 | 20.72 | 22.65 [17.10, 28.20] | 1.93 [−0.14, 4.00] |
| trained-4-1 | 43.67 | 42.93 [37.37, 48.48] | −0.74 [−2.70, 1.22] |
| trained-4-2 | 43.88 | 44.03 [38.23, 49.82] | 0.15 [−0.11, 0.41] |
| trained-5-0 | 5.31 | 5.70 [0.14, 11.26] | 0.39 [−0.42, 1.19] |
| trained-5-1 | 18.43 | 17.64 [12.26, 23.02] | −0.79 [−3.96, 2.38] |
| trained-5-2 | 43.25 | 43.44 [36.31, 50.57] | 0.19 [−0.35, 0.73] |

Against variable-0, V7 lost 9.44 bb/100 [−15.71, −3.17] and V6 lost 8.63 [−14.69, −2.56]. This fresh sample gives evidence of an exploitable style even though both bots beat the fixed 95% bettor. The paired interval for the change between versions includes zero. Across the seven fixed sizes, the largest absolute change in the point estimate was 0.19 bb/100.

## Measurement and limits

I used 10,000 pilot pairs per opponent and froze the policy before evaluating. Each 500-pair session starts with empty statistics. Both legs use the same deal with seats reversed. Observation updates wait for both legs. The ladder used 10 million hands, attacks 3.6 million, the sizing sweep 700,000, and control games 300,000. The separate forward prediction check used 300,000 hands. Intervals are pointwise normal approximations using independent session means and 1.96 standard errors. Within each opponent, versions share deals. Attackers also share test deals with each other.

The simulator assumes both hands are visible at showdown. Selective reveals, short sessions, nonlinear bluffing patterns and changes in strategy can bias the estimates. The learned response compares a shove with folding and approximates equity against a caller. It may overestimate the profit of a shove when only strong hands call. Exact exploitability remains unknown. Match results apply to fixed-work solving with the history checkpoint. The one-second interface can sample additional postflop worlds.

All 73 tests passed. The audit recomputed the reported intervals and replayed the final session for each matchup and policy. In a separate 1,000-hand replay the public observation interface matched the simulator’s model statistics.

The [README](README.md) gives commands and integration details. [V6 results](REPORT-v6.md) document the original regression.
