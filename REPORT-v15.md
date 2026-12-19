# FullHouse V15b · Defending against manipulated bet sizes

**V15b regained +28.10 [+21.80, +34.40] bb/100 against `counter-response-4` on the three-way confirmation deals.** It earned +52.48 [+46.45, +58.52] bb/100, compared with +24.38 [+18.04, +30.72] for V14c and +52.95 [+46.94, +58.96] for V13. The paired difference from V13 was −0.47 [−2.01, +1.08] bb/100. This estimates how much of the earlier loss was recovered. A confidence interval that includes zero does not establish equivalence.

[Interactive results](resilience-final-results.html) · [Run instructions](README.md) · [Previous report](REPORT-v14.md)

![Paired change in big blinds per 100 hands](resilience-final-summary.svg)

## What went wrong

V14c treated repeated responses to small bets as an invitation to apply more pressure. In the diagnostic, `counter-response-4` raised 20.4% of the time it faced a preflop bet and folded to only 28.8% of larger leads. Counter-raising into this range lost profit. V15b backs off that adjustment when the opponent opens selectively but often re-raises. It continues updating the statistics after every completed hand.

The six searches against V14c also discovered a separate vulnerability. An occasional oversized preflop opening could disable the postflop defense. The strongest validation opponent used that tactic and often limited the size of its opening bets after the flop. Across the six opponents, disabling both tactics changed V14c’s return by +61.88 [+51.83, +71.93] bb/100 on diagnostic deals. The attacker with the highest validation return took V14c from +129.67 to −40.46 bb/100 when oversized preflop openings were enabled on those deals.

[Original matchup](resilience-focus.csv) · [Public action frequencies](resilience-behavior.csv) · [Attacker controls](resilience-diagnostic.csv)

## From prototype to final policy

* The V15 prototype combined evidence across slightly different raise sizes and reconsidered preflop overbets in light of postflop pressure. Against the six V14c attackers the paired gain was +78.28 [+66.61, +89.95] bb/100 in development and +89.11 [+80.92, +97.31] on the separate check. Those samples used 10,000 and 20,000 duplicate pairs per opponent.
* New opponents trained against V15 exposed two problems. Some trapped speculative counter-raises with strong hands. Others defeated the new rule by crossing an opening-size cutoff. On the same six prototype attackers, V15 earned −6.95 [−10.95, −2.94] bb/100 and V15b earned +72.94 [+69.45, +76.42]. This is a development comparison because these opponents informed V15b.
* V15b reduces speculative re-raises if public showdowns and folds give little evidence of bluffs. It weights oversized preflop openings by average stack commitment. Repeated large re-raises can also activate the defense when smaller opening bets mask the pressure. These rules use public actions and genuinely revealed cards. The bot does not receive opponent labels, hidden cards or switch times.
* In the size stress test, changing the requested opening from 4.50 to 4.75 times the matched pot drove V15 from +220.85 to −42.40 bb/100. V15b earned +203.67 and +202.54 on those same two tests. Results are specific to the tested opponent and vary with chip rounding.

[Development](resilience-dev.csv) · [Check](resilience-check.csv) · [Prototype attackers](resilience-final-unseen.csv) · [Opening-size stress](resilience-final-stress.csv)

## Paired results

Net bb/100 from the bot’s perspective. Positive changes favor V15b over V14c. Brackets show pointwise 95% confidence intervals. The first three rows use different deals for the same opponent.

| Matchup | V14c | V15b [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| counter-response-4 | +21.02 | +53.00 [+47.04, +58.96] | +31.97 [+26.26, +37.69] |
| Independent repeat | +24.22 | +48.67 [+42.12, +55.21] | +24.45 [+18.50, +30.39] |
| Three-way comparison | +24.38 | +52.48 [+46.45, +58.52] | +28.10 [+21.80, +34.40] |
| Six V14c attackers | −10.23 | +73.59 [+69.70, +77.49] | +83.82 [+80.33, +87.31] |
| Six V14c attackers on new cards | −12.85 | +70.11 [+66.04, +74.17] | +82.95 [+79.66, +86.25] |
| Six prototype attackers | +4.70 | +72.94 [+69.45, +76.42] | +68.23 [+65.02, +71.45] |
| Six final V15b attackers | +15.72 | +42.57 [+39.05, +46.08] | +26.84 [+23.92, +29.76] |
| Other 68 earlier opponents | +57.61 | +57.63 [+55.66, +59.60] | +0.02 [−0.02, +0.06] |
| Ten ladder opponents | +457.34 | +457.34 [+453.12, +461.57] | 0.00 [0.00, 0.00] |
| Stack commitment sweep | +124.03 | +124.03 [+109.19, +138.86] | 0.00 [0.00, 0.00] |
| Sizing controls | +533.84 | +533.84 [+510.18, +557.50] | 0.00 [0.00, 0.00] |

The other 68 historical opponents exclude the target and the six V14c attackers. Of those 68, 28 had at least one pair with different returns. No other opponent in the 75-player bank had a pointwise 95% interval entirely below zero for the change. The lowest absolute win rate in the main bank was `v13-response-5` at +10.02 [+2.91, +17.12] bb/100. Group averages can hide individual weaknesses.

[Summary](resilience-final-summary.csv) · [All 75 opponents](resilience-final-attacks.csv) · [Repeat](resilience-final-replication.csv) · [Three-way check](resilience-final-confirm.csv)

## Attacks trained directly against V14c

| Opponent | V14C | V15B [95% CI] | V15B − V14C [95% CI] |
|---|---:|---:|---:|
| v14c-response-0 | −11.94 | 45.32 [38.53, 52.11] | 57.26 [50.71, 63.80] |
| v14c-response-1 | −47.73 | 211.78 [202.10, 221.47] | 259.51 [249.52, 269.49] |
| v14c-response-2 | −4.88 | 34.57 [28.89, 40.24] | 39.45 [32.93, 45.96] |
| v14c-response-3 | −1.32 | 62.41 [55.48, 69.35] | 63.73 [55.99, 71.48] |
| v14c-response-4 | −2.40 | 31.68 [24.99, 38.38] | 34.09 [27.92, 40.25] |
| v14c-response-5 | 6.91 | 55.79 [47.77, 63.82] | 48.89 [41.33, 56.45] |

## Full ladder on fresh cards

| Opponent | Blueprint | Solve | V14C | V15B [95% CI] | V15B − V14C [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 604.35 | 506.95 | 881.38 | 881.38 [856.76, 905.99] | 0.00 [0.00, 0.00] |
| Always-call | 497.86 | 1357.70 | 1816.92 | 1816.92 [1800.61, 1833.22] | 0.00 [0.00, 0.00] |
| Always-raise | 398.69 | 616.45 | 1063.13 | 1063.13 [1043.78, 1082.48] | 0.00 [0.00, 0.00] |
| TAG | −109.18 | 10.75 | 51.28 | 51.28 [45.40, 57.17] | 0.00 [0.00, 0.00] |
| Equity | −101.50 | 71.97 | 204.49 | 204.49 [194.08, 214.91] | 0.00 [0.00, 0.00] |
| Tracker | −146.43 | 78.67 | 169.70 | 169.70 [160.85, 178.56] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −97.34 | 54.10 | 99.05 | 99.05 [91.92, 106.18] | 0.00 [0.00, 0.00] |
| Blocker | −93.24 | −6.77 | 50.39 | 50.39 [43.68, 57.11] | 0.00 [0.00, 0.00] |
| Switchback | −21.94 | 84.23 | 124.52 | 124.52 [116.31, 132.72] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −96.48 | −9.04 | 112.58 | 112.58 [105.91, 119.24] | 0.00 [0.00, 0.00] |

In 10 of 10 matchups, V14c and V15b had identical net returns on every duplicate pair. Unchanged scores are evidence about the tested deals only. The baseline solver and blueprint columns are included for context.

[Ladder with every interval](resilience-final-ladder.csv) · [Commitment sweep](resilience-final-sweep.csv) · [Sizing controls](resilience-final-controls.csv)

## Final adversarial test

Six independent searches optimized against V15b’s full fixed-work decision path and opponent updates. Each winner played both V14c and V15b on another stream. V15b had positive point estimates in 6 of six matchups and intervals entirely above zero in 6.

| Opponent | V14C | V15B [95% CI] | V15B − V14C [95% CI] |
|---|---:|---:|---:|
| v15b-response-0 | 42.58 | 44.55 [38.05, 51.04] | 1.97 [0.11, 3.82] |
| v15b-response-1 | 23.62 | 37.68 [30.40, 44.95] | 14.06 [8.58, 19.54] |
| v15b-response-2 | 9.81 | 23.07 [17.92, 28.22] | 13.26 [7.42, 19.09] |
| v15b-response-3 | −6.66 | 46.08 [38.73, 53.44] | 52.74 [45.98, 59.50] |
| v15b-response-4 | 11.91 | 28.26 [22.16, 34.36] | 16.34 [10.55, 22.14] |
| v15b-response-5 | 13.07 | 75.76 [67.20, 84.32] | 62.69 [53.38, 71.99] |

[Final adversaries](resilience-final-direct.csv)

## Check after narrowing the response to large bets

The first V15b run lost 3.13 bb/100 relative to V14c against `variable-2` (95% interval −4.98 to −1.27). This prompted a change. V15b now reduces the weight of its extra pressure when oversized openings commit 11–19% of the available stack, down from 12–40%. The revised attack bank is a development comparison. The new runs covered the ten reference opponents, the sweep, controls and 27 opponents from older attack families. The other 48 opponents in the main bank and the original stress cases could open for at most 19 additional chips out of 198. Their decisions and existing scores are unaffected.

These two opponents then played on a [new deal stream](resilience-final-review.csv) reserved until after the adjustment. The cards are new, but both strategies were known.

| Opponent | V14C | V15B [95% CI] | V15B − V14C [95% CI] |
|---|---:|---:|---:|
| counter-response-4 | 20.78 | 51.90 [45.08, 58.72] | 31.12 [25.05, 37.19] |
| variable-2 | 32.86 | 32.86 [27.45, 38.26] | 0.00 [0.00, 0.00] |

## Large openings outside the training range

The [additional stress test](resilience-final-large.csv) varies the strongest V14c validation opponent’s oversized preflop opening, with 25,000 duplicate pairs at each size. Openings from 5 to 10 times the matched pot risk about 10% to 20% of the stack above the big blind.

| Opponent | V14C | V15B [95% CI] | V15B − V14C [95% CI] |
|---|---:|---:|---:|
| 5.00 pot | −48.81 | 193.64 [172.78, 214.49] | 242.44 [223.80, 261.09] |
| 6.00 pot | −40.53 | 191.02 [170.94, 211.10] | 231.55 [214.21, 248.89] |
| 7.50 pot | −35.71 | 94.96 [80.12, 109.80] | 130.67 [117.73, 143.61] |
| 9.00 pot | −32.43 | 15.18 [4.45, 25.91] | 47.61 [40.66, 54.57] |
| 10.00 pot | −30.21 | −30.21 [−41.93, −18.49] | 0.00 [0.00, 0.00] |

At 10× pot the extra response switches off and the old loss returns. The 10× result is a weakness against a deliberate variation on one attacker. Its relevance to other players opening to 21 bb is unknown. The next experiment should test whether observed folds to larger leads and the frequency of oversized openings distinguish this opponent from value-heavy opponents like `variable-2`. Train against a wider range of opening sizes and reserve new opponents and deals before changing the rule again.

## Method and limits

* The final tables cover **69.7 million simulated hands**. This counts each policy’s matches once. Training, selection, diagnostics, development and test replays are excluded. Each primary matchup used 100,000 duplicate pairs per policy, or 200,000 hands. The short stress, sweep and sizing controls used 25,000 pairs per policy. Both seats start a pair with the same model state. Both updates are committed after the pair.
* All three search rounds used six starting vectors, eight generations of 18 candidates per search and 17 archived candidates per search for validation. Each generation used 500 duplicate pairs per candidate. Each validation used 4,000 pairs. Search, selection and match streams were distinct. The later searches share the same strategy family and starting vectors. Earlier attacker outcomes informed development. The V15b search winners were evaluated before the final risk adjustment. Their largest allowed opening increment is 17 chips out of 198, below the 11% threshold. These searches cannot test the revised interval.
* Intervals use independent sessions of 500 pairs, with the sample standard error multiplied by 1.96. Changes are paired within a session. Group results average opponents within a session before estimating uncertainty. Intervals exclude training uncertainty and have no multiple-testing correction. The direct searches provide empirical exploit tests and cannot bound Nash exploitability.
* The CFR checkpoint and lookup tables are unchanged. Tests use the fixed-work solver. A clock budget can produce different decisions. The intervention still depends on frequency thresholds, selective showdowns and a finite bet abstraction. Longer sessions, new trap strategies and different stack depths need separate testing.
