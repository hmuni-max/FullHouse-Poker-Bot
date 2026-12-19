# FullHouse V14c · Defending small bets

**Against the six opponents trained to attack V13, V14c gained +63.11 [+60.18, +66.03] bb/100 on reserved deals.** V13 earned +3.49 [+0.72, +6.26] and V14c earned +66.60 [+63.07, +70.13]. Against six additional opponents trained on the intermediate V14b policy, V14c earned +30.07 [+26.62, +33.51] bb/100.

[Explore the results](ambush-final-results.html) · [Prototype results](ambush-results.html) · [Reproduction guide](README.md) · [V13 report](REPORT-v13.md)

![Paired changes in win rate](ambush-final-summary.svg)

## What went wrong

The first six opponents trained against V13’s full fixed-work solver and its online model. They could raise small postflop bets with different value and bluff thresholds, change regimes at irregular intervals, tighten thin river calls and muck a losing hand when entitled to show second. They switched 5 to 30 times per 500-pair session on the main stream. Each search used eight rounds of 18 candidates, followed by 17 candidates scored on 4,000 separate duplicate pairs. Four of six V13 winners made money at selection.

Across 48,000 audited hands V13 made 10,330 eligible small bets. Opponents raised 3,478 times. They mucked 850 of 909 eligible losing hands. All 1,119 all-in showdowns stayed visible. Folds provided no hole cards. On the primary deals, enabling the targeted response changed V13’s profit by −26.87 [−29.25, −24.49] bb/100. Allowing losing hands to be mucked changed it by −0.50 [−1.05, +0.05]. The larger effect came from the betting response. The interval for mucking alone includes zero. Turning off only V13’s added probes still left ordinary small bets exposed.

[Visibility audit](ambush-trace.csv) · [Ablations](ambush-diagnostic.csv) · [Matched effects](ambush-effects.csv)

## How the defense changed

1. **V14 prototype.** Measure how often the opponent raises small leads at a recurring ratio across different pot sizes. Discount that evidence if larger leads draw the same response. Shift some bets to two-thirds pot and defend more conservatively against re-raises. The development gain averaged +21.48 [+11.98, +30.97] bb/100. On a separate check it was +32.59 [+26.55, +38.62]. The prototype improved against all six V13 attackers on both 100,000-pair streams.
2. **V14b.** Six direct searches found a weakness in that conservative response. Against `anti-probe-14-3`, profit dropped from +53.78 for V13 to −0.02 for the prototype. Its independent 200,000-pair repeat put the prototype at −5.43 [−8.90, −1.97]. V14b can now re-raise when the opponent responds aggressively to a lead but rarely opens large. It reduces this play against frequent large openers and preserves V13’s strategy against frequent extreme preflop raises. On the confirmation stream, the final V14c revision earned +68.75 [+62.28, +75.22], a change of +23.37 [+16.27, +30.47] versus V13.
3. **V14c.** Blocker uses one size across its postflop raises. V14b overreacted and dropped from V13’s +53.97 to +8.08 bb/100 against it. V14c restored +53.97 on those deals and tied V13 at +51.05 on a separate stream. V14c now needs at least three postflop openings above twice the pot before changing its response. This condition depends on public actions alone.

The V14b development check gained +62.77 [+55.71, +69.82] against the V13 attackers and +32.16 [+25.25, +39.07] against the prototype attackers. These 12 opponents informed the revision. The confirmation panel uses new deals relative to development. The last six searches were withheld from V14b development. No searches trained directly against V14c. The independent ladder repeat checks the final safeguard on fresh cards.

[Prototype check](ambush-check.csv) · [Revision check](ambush-counter-check.csv) · [Prototype follow-up](ambush-followup.csv)

## Matched results

All figures are net bb/100 from the bot’s perspective. Each bracket gives a pointwise 95% confidence interval. Positive changes favor V14c. The phase rows split the first group according to the actual irregular schedule.

| Group | V13 | V14c [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|
| Six V13 probe attackers | +4.28 | +64.46 [+60.89, +68.03] | +60.18 [+57.20, +63.16] |
| During value periods | +15.12 | +40.74 [+36.40, +45.08] | +25.62 [+21.94, +29.29] |
| During bluff periods | −8.40 | +103.59 [+97.81, +109.36] | +111.99 [+106.40, +117.58] |
| Six V13 probe attackers on reserved deals | +3.49 | +66.60 [+63.07, +70.13] | +63.11 [+60.18, +66.03] |
| Six prototype attackers on reserved deals | +26.45 | +61.21 [+57.52, +64.91] | +34.77 [+31.43, +38.11] |
| Six attackers trained on V14b | +28.02 | +30.07 [+26.62, +33.51] | +2.05 [−0.03, +4.13] |
| 51 earlier attackers | +56.16 | +56.17 [+54.16, +58.17] | +0.00 [−0.09, +0.10] |
| Ten ladder opponents | +461.74 | +461.74 [+457.65, +465.83] | +0.00 [+0.00, +0.00] |
| Independent ladder repeat | +459.55 | +459.55 [+455.45, +463.64] | +0.00 [+0.00, +0.00] |
| Stack commitment sweep | +118.46 | +118.46 [+105.65, +131.26] | +0.00 [+0.00, +0.00] |
| Sizing controls | +559.79 | +559.79 [+533.27, +586.32] | +0.00 [+0.00, +0.00] |

[Summary data](ambush-final-summary.csv) · [Full attack bank](ambush-final-attacks.csv) · [Stack sweep](ambush-final-sweep.csv) · [Sizing controls](ambush-final-controls.csv)

## Full ladder

| Opponent | Blueprint | Solve | V13 | V14C [95% CI] | V14C − V13 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 607.98 | 497.43 | 880.29 | 880.29 [857.07, 903.52] | 0.00 [0.00, 0.00] |
| Always-call | 504.98 | 1365.65 | 1813.43 | 1813.43 [1797.03, 1829.83] | 0.00 [0.00, 0.00] |
| Always-raise | 416.71 | 624.47 | 1091.54 | 1091.54 [1070.98, 1112.09] | 0.00 [0.00, 0.00] |
| TAG | −95.68 | 9.21 | 55.96 | 55.96 [50.08, 61.84] | 0.00 [0.00, 0.00] |
| Equity | −99.38 | 75.13 | 201.97 | 201.97 [192.17, 211.76] | 0.00 [0.00, 0.00] |
| Tracker | −145.29 | 76.62 | 166.74 | 166.74 [157.89, 175.59] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −85.42 | 49.08 | 104.60 | 104.60 [96.89, 112.30] | 0.00 [0.00, 0.00] |
| Blocker | −82.89 | −8.21 | 53.97 | 53.97 [46.66, 61.28] | 0.00 [0.00, 0.00] |
| Switchback | −20.12 | 91.93 | 132.13 | 132.13 [124.81, 139.45] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −95.42 | −0.94 | 116.77 | 116.77 [109.91, 123.64] | 0.00 [0.00, 0.00] |

V13 and V14c had identical results for every duplicate pair against all ten ladder opponents, including the separate repeat. Among the 51 older attackers and ten ladder opponents, 8 had lower rounded point estimates. `v9-response-3` changed by -2.44 [-4.17, -0.72] bb/100. This cannot prove that all previous gains are preserved. The lowest V14c result in the main attack bank was `v13-response-5` at +2.71 [−4.32, +9.73].

[Ladder with intervals for all policies](ambush-final-ladder.csv)

### Independent ladder repeat

These 100,000 duplicate pairs per opponent were dealt after the last change. Across all ten opponents the paired change was +0.00 [+0.00, +0.00] bb/100.

| Opponent | V13 | V14C [95% CI] | V14C − V13 [95% CI] |
|---|---:|---:|---:|
| Random | 884.13 | 884.13 [861.43, 906.83] | 0.00 [0.00, 0.00] |
| Always-call | 1805.33 | 1805.33 [1787.31, 1823.36] | 0.00 [0.00, 0.00] |
| Always-raise | 1075.97 | 1075.97 [1056.27, 1095.67] | 0.00 [0.00, 0.00] |
| TAG | 54.93 | 54.93 [49.58, 60.27] | 0.00 [0.00, 0.00] |
| Equity | 209.74 | 209.74 [200.37, 219.11] | 0.00 [0.00, 0.00] |
| Tracker | 171.05 | 171.05 [161.82, 180.29] | 0.00 [0.00, 0.00] |
| Adaptive bandit | 102.63 | 102.63 [95.14, 110.12] | 0.00 [0.00, 0.00] |
| Blocker | 51.05 | 51.05 [43.88, 58.22] | 0.00 [0.00, 0.00] |
| Switchback | 126.20 | 126.20 [118.60, 133.80] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | 114.43 | 114.43 [107.82, 121.03] | 0.00 [0.00, 0.00] |

[Independent ladder data](ambush-final-fresh.csv)

## Confirmation on reserved deals

The first six rows target V13 and the last six target the V14 prototype. Each opponent played 100,000 new duplicate pairs per bot.

| Opponent | V13 | V14C [95% CI] | V14C − V13 [95% CI] |
|---|---:|---:|---:|
| anti-probe-13-0 | 0.55 | 77.89 [70.57, 85.21] | 77.34 [70.63, 84.06] |
| anti-probe-13-1 | −22.63 | 114.72 [107.20, 122.23] | 137.34 [129.71, 144.97] |
| anti-probe-13-2 | 14.28 | 47.76 [40.97, 54.55] | 33.48 [26.84, 40.11] |
| anti-probe-13-3 | 9.89 | 48.25 [41.81, 54.68] | 38.36 [31.59, 45.12] |
| anti-probe-13-4 | 24.83 | 41.13 [35.19, 47.07] | 16.30 [11.13, 21.48] |
| anti-probe-13-5 | −5.97 | 69.86 [63.13, 76.60] | 75.83 [69.07, 82.59] |
| anti-probe-14-0 | −4.79 | 49.72 [43.53, 55.92] | 54.52 [48.07, 60.96] |
| anti-probe-14-1 | −7.41 | 88.39 [80.79, 95.99] | 95.80 [87.63, 103.97] |
| anti-probe-14-2 | 26.81 | 42.45 [34.47, 50.43] | 15.64 [8.51, 22.78] |
| anti-probe-14-3 | 45.38 | 68.75 [62.28, 75.22] | 23.37 [16.27, 30.47] |
| anti-probe-14-4 | 62.94 | 66.01 [59.87, 72.15] | 3.06 [−3.00, 9.12] |
| anti-probe-14-5 | 35.76 | 51.97 [44.76, 59.17] | 16.21 [8.61, 23.82] |

[Confirmation data](ambush-final-confirmation.csv)

## Searches trained against V14b

The six new attackers were trained and selected directly against frozen V14b using the same search family. Their evaluation cards were separate from search and selection. V14c had positive point estimates in 6 of six matchups. In 6 the interval was entirely above zero. The lowest estimate was `counter-response-1` at +17.84 [+11.37, +24.32].

| Opponent | V13 | V14C [95% CI] | V14C − V13 [95% CI] |
|---|---:|---:|---:|
| counter-response-0 | 6.22 | 26.15 [20.11, 32.18] | 19.93 [14.20, 25.66] |
| counter-response-1 | 12.65 | 17.84 [11.37, 24.32] | 5.19 [2.54, 7.85] |
| counter-response-2 | 14.52 | 29.37 [22.64, 36.10] | 14.85 [8.33, 21.37] |
| counter-response-3 | 61.00 | 61.00 [55.62, 66.37] | 0.00 [0.00, 0.00] |
| counter-response-4 | 53.44 | 26.68 [20.13, 33.23] | −26.76 [−31.59, −21.93] |
| counter-response-5 | 20.28 | 19.37 [13.20, 25.54] | −0.91 [−6.67, 4.84] |

[Fresh attack results](ambush-final-unseen.csv)

## Independent regression checks

The change against the six V14b search winners averaged +2.05 [−0.03, +4.13] bb/100. The change against `counter-response-4` was −26.76 [−31.59, −21.93] bb/100. The table below repeats that matchup and the three V9 opponents with the largest absolute V14b changes on another 100,000 pairs each. Selection was post-hoc. The repeat uses separate cards.

| Opponent | V13 | V14C [95% CI] | V14C − V13 [95% CI] |
|---|---:|---:|---:|
| v9-response-3 | 52.97 | 52.15 [45.65, 58.64] | −0.83 [−2.05, 0.40] |
| v9-response-4 | 42.96 | 41.15 [34.03, 48.26] | −1.82 [−6.33, 2.70] |
| v9-response-6 | 32.41 | 32.29 [25.94, 38.64] | −0.13 [−0.39, 0.14] |
| counter-response-4 | 60.97 | 29.53 [22.07, 36.99] | −31.44 [−37.63, −25.24] |

The three V9 intervals for the change include zero in this repeat. The remaining gap against `counter-response-4` persisted. V14c won +29.53 bb/100, but V13 won +60.97, a paired change of −31.44 [−37.63, −25.24]. This is a material open weakness against a newly trained opponent. It was outside the original ladder.

[Regression check data](ambush-final-repeat.csv)

## How to interpret the evidence

All 144 tests passed. The result checks included replaying selected sessions, comparing the public adapter with the simulator, and recalculating win rates and intervals from the pair scores. Both offline comparison pages were checked against the saved scores.

* The full evaluation covers **89.4 million simulated hands** after counting shared comparisons once. Shared policy runs are included in both dashboards. V14b scores are in the underlying data. This excludes training, development, intermediate checks and audit replays. The main attack bank, ladder, confirmation and new searches use 100,000 duplicate pairs per opponent and policy. Each pair plays the same cards with the seats reversed. Sizing and stress panels use 25,000 pairs. The prototype follow-up uses 200,000 pairs.
* Both legs see the same pre-pair model. Updates are committed after both hands. The model resets every 500 pairs. Each estimate uses session returns, and each change uses within-session differences. Group means weight opponents equally and keep common seeds together. Intervals use the sample standard error times 1.96. They exclude training variability and multiple-comparison adjustment.
* The main bank and ladder reuse the prototype’s evaluation deals to compare all policies. Some outcomes were seen during revision. The confirmation deals were reserved during V14b development. Some V14b results were visible before the final safeguard. The separate ladder repeat was played after the final freeze. The extra visibility, timing and targeting controls apply to the prototype. The old opponents come from a finite bank, and the three search rounds share a policy family and six starting points.
* These are empirical response tests. They cannot bound Nash exploitability. The CFR checkpoint was held fixed. The bot uses the fixed-work solver, abstract bet sizes and equity estimates against random holdings in the new response. A one-second server budget, longer sessions, different muck rules or a stronger adversary can change results.
* Next, investigate why V14c leaves profit on the table against `counter-response-4`. Test opponents that intentionally induce counter-raises before switching to traps, vary their response sizes continuously and play longer sessions. Use a new family of best-response policies and predeclare a non-inferiority margin for the historical ladder.
