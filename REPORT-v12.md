# FullHouse V12 · When the bluffs stop

**V12 gained 34.16 bb/100 [31.84, 36.49] against the six opponents trained on V11.** On the same deals, V11 lost 11.91 bb/100 and V12 won 22.26. The second deal stream gave a paired change of 34.95 [32.35, 37.55] bb/100. Across 33 older adversaries the change averaged −0.01 [−0.05, 0.04]. The ten ladder results held steady. One older matchup showed a small decline, examined below.

[Open the interactive comparison](shift-results.html) · [Reproduce the run](README.md) · [Previous report](REPORT-v11.md)

## What the opponents exploited

A player who bluffs repeatedly can convince V11 to call more often. The player can then switch to value betting and keep getting those calls. To isolate this effect I played each opponent again on the same cards, turning off only the early targeted overbet bluffs. The late strategy was identical in both runs. The late **history effect** measures the bot’s return with the early bluffs minus its return without them. It includes every downstream consequence of the changed public history.

The initial [diagnostic](shift-diagnosis.csv) found a negative effect for all six attackers. Against `v11-response-0`, V11 earned 37.73 bb/100 after the switch when early bluffs were absent and lost 36.03 when they were present. The difference was −73.76 [−94.63, −52.89].

V12 watches how often an opponent makes a medium-sized overbet raise when facing a bet. Opening bets alone were misleading because a player could keep opening frequently with strong hands. Once frequent raises establish a pattern, a sustained decline gradually removes V11’s extra calls and raises. Renewed pressure can restore them. The rule sees public actions only. It leaves the blueprint, solver, preflop policy and near-all-in rules intact.

## Did the change work?

All figures are bot net bb per 100 hands. Each switcher played 100,000 duplicate pairs per policy in each of two independent deal streams. Positive paired changes favor V12.

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| v11-response-0 | −23.04 | 12.88 [7.20, 18.56] | 35.92 [32.13, 39.70] |
| v11-response-1 | −3.16 | 32.74 [27.23, 38.26] | 35.90 [31.94, 39.86] |
| v11-response-2 | −13.08 | 21.18 [15.33, 27.02] | 34.26 [29.43, 39.08] |
| v11-response-3 | −13.33 | 27.75 [22.46, 33.04] | 41.08 [37.80, 44.36] |
| v11-response-4 | 10.32 | 29.99 [24.14, 35.85] | 19.67 [16.73, 22.61] |
| v11-response-5 | −29.18 | 8.99 [2.89, 15.09] | 38.17 [34.15, 42.19] |

| Group | V11 | V12 | Paired change [95% CI] |
|---|---:|---:|---:|
| Switchers, first stream | −11.91 | 22.26 | 34.16 [31.84, 36.49] |
| Switchers, second stream | −12.18 | 22.77 | 34.95 [32.35, 37.55] |
| Before switch | 9.53 | 9.57 | 0.04 [−0.17, 0.25] |
| After switch | −23.36 | 22.95 | 46.31 [43.16, 49.45] |
| After switch without early bluffs | 41.57 | 41.86 | 0.29 [0.08, 0.49] |
| Effect of early bluffs on late play | −64.93 | −18.91 | 46.02 [42.91, 49.13] |
| 33 earlier adversaries | 57.99 | 57.98 | −0.01 [−0.05, 0.04] |
| V10 attackers, first stream | 30.37 | 30.34 | −0.03 [−0.29, 0.23] |
| V10 attackers, second stream | 28.93 | 28.91 | −0.02 [−0.25, 0.21] |

V12 recovered about 71% of the profit lost to misleading early bluffs. The estimated effects were −64.93 [−68.65, −61.22] for V11 and −18.91 [−20.87, −16.96] bb/100 for V12. The table below uses the first stream. Each session lasts 500 pairs. [Full phase results](shift-history.csv) · [Group estimates](shift-summary.csv)

| Opponent | Pairs before switch | V11 late | V12 late [95% CI] | V11 history effect | V12 history effect [95% CI] |
|---|---:|---:|---:|---:|---:|
| v11-response-0 | 137 | −36.91 | 12.57 [6.46, 18.68] | −73.52 | −24.08 [−27.90, −20.26] |
| v11-response-1 | 113 | −6.26 | 40.20 [34.75, 45.64] | −62.66 | −16.34 [−20.04, −12.64] |
| v11-response-2 | 83 | −14.47 | 26.55 [20.41, 32.70] | −53.57 | −12.54 [−17.32, −7.76] |
| v11-response-3 | 168 | −37.62 | 24.25 [18.26, 30.23] | −88.23 | −26.36 [−30.76, −21.96] |
| v11-response-4 | 225 | −16.65 | 18.88 [12.09, 25.67] | −51.20 | −17.05 [−21.32, −12.77] |
| v11-response-5 | 61 | −28.24 | 15.23 [8.83, 21.63] | −60.42 | −17.11 [−21.07, −13.15] |

![Cost of earlier bluffs after the switch](shift-recovery.svg)

In the first 25 pairs after a switch, the earlier bluffs cost V12 an estimated 74.07 bb/100 relative to the control. By pairs 201–275, the cost was 3.06 [0.25, 5.87]. V11 still gave up 61.48 bb/100 over that later window. These are differences relative to the control. V12 earned positive net returns over the full late phase against all six opponents. The [time bins](shift-recovery.csv) use the first 275 pairs after the switch so every opponent contributes throughout. The bins have different widths.

## Full ladder

V12 matched V11’s pair scores exactly across all ten ladder opponents, all seven stack fractions and all three sizing controls. This is evidence for preserving those results on these deals. A change in opponent behavior or session length could produce different results. All four policies played each opponent on identical deals. The [full CSV](shift-ladder.csv) includes uncertainty for each policy. Solve uses population priors. V11 and V12 both learn online.

| Opponent | Blueprint | Solve | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 591.60 | 513.14 | 879.98 | 879.98 [854.10, 905.86] | 0.00 [0.00, 0.00] |
| Always-call | 505.69 | 1358.69 | 1815.46 | 1815.46 [1798.36, 1832.57] | 0.00 [0.00, 0.00] |
| Always-raise | 388.64 | 616.26 | 1079.57 | 1079.57 [1059.97, 1099.16] | 0.00 [0.00, 0.00] |
| TAG | −100.92 | 15.71 | 53.38 | 53.38 [47.25, 59.51] | 0.00 [0.00, 0.00] |
| Equity | −95.55 | 75.32 | 216.23 | 216.23 [206.65, 225.81] | 0.00 [0.00, 0.00] |
| Tracker | −135.77 | 70.95 | 164.43 | 164.43 [155.96, 172.90] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −97.90 | 54.83 | 103.32 | 103.32 [95.86, 110.78] | 0.00 [0.00, 0.00] |
| Blocker | −93.45 | −9.48 | 54.38 | 54.38 [46.83, 61.94] | 0.00 [0.00, 0.00] |
| Switchback | −12.44 | 91.60 | 139.74 | 139.74 [131.85, 147.64] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −104.55 | −3.59 | 109.02 | 109.02 [102.64, 115.40] | 0.00 [0.00, 0.00] |

## How robust are the gains?

V12 stayed positive at all seven timings. When the attacker switched 30% into a session, the paired gain reached 31.09 [23.18, 39.01] bb/100. When it kept bluffing through the entire session, the two versions produced identical scores. The sweep varies only the timing parameter of `v11-response-1`, the strongest validation attacker. At 0% it starts in value mode. At 100% the initial phase lasts the full session. Each setting uses the same 25,000 duplicate pairs per policy.

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| 0% | 45.69 | 45.96 [33.69, 58.23] | 0.28 [−0.26, 0.81] |
| 6% | 32.72 | 42.38 [30.06, 54.70] | 9.66 [4.48, 14.84] |
| 15% | 1.63 | 35.36 [21.48, 49.25] | 33.74 [25.61, 41.86] |
| 30% | −9.14 | 21.95 [8.06, 35.84] | 31.09 [23.18, 39.01] |
| 50% | 0.29 | 18.50 [2.75, 34.24] | 18.21 [13.06, 23.37] |
| 75% | 14.62 | 16.69 [2.91, 30.47] | 2.06 [0.55, 3.58] |
| 100% | 33.49 | 33.49 [19.26, 47.73] | 0.00 [0.00, 0.00] |

### Previous challenges

One small trade-off appeared against `v10-response-1`. The paired change was −0.49 [−1.30, 0.32] on the primary deals and −0.28 [−0.54, −0.02] in replication. A [separate follow-up](shift-followup.csv) on 500,000 new pairs showed −0.20 [−0.42, 0.02]. V12 still earned 18.51 [15.37, 21.66] bb/100 there. Pooling all three sets gives −0.25 [−0.45, −0.06]. This pooled estimate is exploratory because the matchup was selected after seeing the replication. The consistent direction suggests a small cost against a persistent bluffer. The closest primary result among the 39 was +8.57 [2.49, 14.64] against `v10-response-5`. V12 scored +70.48 against `variable-0` and +112.17 against `v7-response-1`. [All 39 attacks](shift-attacks.csv) · [Independent replication](shift-replication.csv) · [Stack fraction sweep](shift-sweep.csv) · [Sizing controls](shift-controls.csv)

## Method and limits

* **Search.** Six cross-entropy searches used only realized profit against V11’s full fixed-work policy with the opponent model learning online. The attacker uses its own cards, public play, observed fold rates and elapsed session fraction. Each 25-parameter policy switches once, changes value thresholds and size and stops its targeted overbet bluffs. Ordinary betting remains possible. Eight rounds of 18 candidates used 500 pairs each, with four elites. Each search compared 17 archived candidates over 4,000 validation pairs each. These stages used 864,000 and 816,000 simulated hands. Five validation winners profited. Search 4 retained its starting policy. The best validation profit was +55.29 for the attacker, an optimistic selection statistic.
* **Development.** I used 15,000 diagnostic pairs per attacker, a [10,000-pair pilot](shift-dev.csv) and a separate [20,000-pair check](shift-check.csv) before freezing V12. A [decision replay](shift-decisions.csv) matched all 120,000 pilot pair scores across the six attacks and both bots. In the central overbet band, pooled folds were 73.25% for V11 and 73.28% for V12 before the switch, then 75.00% and 88.56% after it. These descriptive frequencies count reached decisions, which can differ by policy.
* **Evaluation.** New deal blocks cover 15.6 million hands for 39 adversaries, 8 million for the ten-opponent ladder, 4.8 million for replication, 2.4 million for the matched controls, 1 million for the size checks and 700,000 for timing. The additional post-hoc check adds 2 million hands, bringing the total to 34.5 million. The 32.5 million simulated hands in the main evaluation count both seats, all tested policies and deliberate card reuse. Both legs use the same pre-pair models. Updates take effect after the second leg. Sessions start from empty statistics.
* **Uncertainty.** Each pointwise 95% interval uses 1.96 standard errors across 200 session means, 50 for sweeps and sizing controls, or 1,000 for the follow-up. Differences use unrounded paired scores. Group estimates average opponents sharing the same cards within each session before computing uncertainty. Intervals omit search uncertainty and multiple-comparison adjustments. Identical pair scores can give zero estimated differences and zero-width intervals.
* **Scope.** The deals are fresh. The attacker policies informed development. V12 has not faced a fresh search targeting its own detector. This restricted response test cannot bound exploitability or establish equilibrium play. The thresholds are heuristic, and the underlying V11 override can exceed the original 18% adjustment limit. Fixed-work results may differ under a wall-clock budget.
* **Next experiment.** Train attackers on V12 that alternate repeatedly or spend occasional bluffs to keep the raise rate high while value betting. Hold out complete strategies as well as deal seeds. Test longer sessions and compare detection delays with the cost of false alarms against persistent bluffers.

## Verification

All 117 discovered tests passed in batches, including the public adapter, model updates, validation winners, hand replay, intervals and matched controls. Ruff lint and formatting checks passed on 128 Python files. The release includes the selected agents, search traces, raw pair scores and reproducible commands.

## Appendix · Independent replication

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| v11-response-0 | −24.45 | 16.59 [10.39, 22.79] | 41.04 [36.95, 45.14] |
| v11-response-1 | −5.88 | 32.08 [25.32, 38.84] | 37.96 [33.46, 42.47] |
| v11-response-2 | −10.98 | 17.72 [11.78, 23.67] | 28.70 [23.89, 33.51] |
| v11-response-3 | −14.21 | 28.25 [22.24, 34.25] | 42.45 [38.81, 46.09] |
| v11-response-4 | 10.64 | 31.42 [24.67, 38.17] | 20.78 [17.75, 23.80] |
| v11-response-5 | −28.18 | 10.57 [4.33, 16.82] | 38.75 [34.22, 43.29] |
| v10-response-0 | 22.69 | 22.69 [16.85, 28.52] | 0.00 [−0.04, 0.04] |
| v10-response-1 | 20.28 | 20.00 [13.59, 26.41] | −0.28 [−0.54, −0.02] |
| v10-response-2 | 51.43 | 51.44 [44.62, 58.25] | 0.01 [−0.01, 0.03] |
| v10-response-3 | 39.07 | 39.08 [32.10, 46.06] | 0.01 [−0.01, 0.04] |
| v10-response-4 | 31.58 | 31.71 [25.20, 38.22] | 0.13 [−1.19, 1.45] |
| v10-response-5 | 8.57 | 8.55 [2.44, 14.66] | −0.02 [−0.05, 0.02] |

## Appendix · Other 33 primary adversaries

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| v10-response-0 | 25.05 | 25.00 [18.54, 31.47] | −0.04 [−0.32, 0.23] |
| v10-response-1 | 23.89 | 23.40 [16.78, 30.01] | −0.49 [−1.30, 0.32] |
| v10-response-2 | 51.34 | 51.24 [44.09, 58.39] | −0.10 [−0.25, 0.06] |
| v10-response-3 | 43.85 | 43.71 [36.84, 50.57] | −0.14 [−0.34, 0.06] |
| v10-response-4 | 29.52 | 30.12 [23.97, 36.27] | 0.60 [−0.70, 1.90] |
| v10-response-5 | 8.57 | 8.57 [2.49, 14.64] | 0.00 [0.00, 0.00] |
| v9-response-0 | 27.75 | 27.75 [22.54, 32.97] | 0.00 [0.00, 0.00] |
| v9-response-1 | 38.08 | 38.08 [31.69, 44.48] | 0.00 [0.00, 0.00] |
| v9-response-2 | 18.72 | 18.72 [14.13, 23.30] | 0.00 [0.00, 0.00] |
| v9-response-3 | 57.08 | 57.08 [50.14, 64.02] | 0.00 [0.00, 0.00] |
| v9-response-4 | 46.86 | 46.86 [38.93, 54.80] | 0.00 [0.00, 0.00] |
| v9-response-5 | 37.27 | 37.27 [31.78, 42.75] | 0.00 [0.00, 0.00] |
| v9-response-6 | 31.44 | 31.44 [24.41, 38.47] | 0.00 [0.00, 0.00] |
| v9-response-7 | 45.23 | 45.23 [40.74, 49.73] | 0.00 [0.00, 0.00] |
| v7-response-1 | 112.17 | 112.17 [104.18, 120.17] | 0.00 [0.00, 0.00] |
| variable-0 | 70.48 | 70.48 [64.89, 76.07] | 0.00 [0.00, 0.00] |
| v8-response-0 | 95.42 | 95.42 [89.28, 101.55] | 0.00 [0.00, 0.00] |
| v8-response-1 | 59.75 | 59.75 [53.13, 66.37] | 0.00 [0.00, 0.00] |
| v8-response-2 | 42.12 | 42.12 [36.98, 47.25] | 0.00 [0.00, 0.00] |
| v8-response-3 | 105.83 | 105.83 [98.29, 113.38] | 0.00 [0.00, 0.00] |
| v8-response-4 | 34.07 | 34.07 [27.60, 40.54] | 0.00 [0.00, 0.00] |
| v7-response-0 | 51.81 | 51.81 [45.26, 58.35] | 0.00 [0.00, 0.00] |
| v7-response-2 | 96.03 | 96.03 [92.33, 99.73] | 0.00 [0.00, 0.00] |
| v7-alternate-2 | 126.82 | 126.82 [122.97, 130.67] | 0.00 [0.00, 0.00] |
| v7-alternate-3 | 79.01 | 79.01 [74.23, 83.78] | 0.00 [0.00, 0.00] |
| variable-1 | 70.98 | 70.98 [64.22, 77.74] | 0.00 [0.00, 0.00] |
| variable-2 | 32.10 | 32.10 [26.61, 37.58] | 0.00 [0.00, 0.00] |
| trained-4-0 | 32.93 | 32.93 [27.02, 38.84] | 0.00 [0.00, 0.00] |
| trained-4-1 | 93.89 | 93.89 [87.94, 99.84] | 0.00 [0.00, 0.00] |
| trained-4-2 | 49.30 | 49.30 [42.60, 55.99] | 0.00 [0.00, 0.00] |
| trained-5-0 | 61.26 | 61.26 [56.01, 66.51] | 0.00 [0.00, 0.00] |
| trained-5-1 | 110.60 | 110.60 [104.31, 116.89] | 0.00 [0.00, 0.00] |
| trained-5-2 | 104.37 | 104.37 [99.87, 108.87] | 0.00 [0.00, 0.00] |

## Appendix · Stack commitment and sizing

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 98.14 | 98.14 [86.57, 109.72] | 0.00 [0.00, 0.00] |
| 55.0% | 94.01 | 94.01 [82.53, 105.49] | 0.00 [0.00, 0.00] |
| 75.0% | 96.27 | 96.27 [84.80, 107.73] | 0.00 [0.00, 0.00] |
| 90.0% | 97.77 | 97.77 [86.65, 108.90] | 0.00 [0.00, 0.00] |
| 98.0% | 97.06 | 97.06 [85.65, 108.46] | 0.00 [0.00, 0.00] |
| 99.5% | 97.64 | 97.64 [85.89, 109.39] | 0.00 [0.00, 0.00] |
| 100.0% | 101.32 | 101.32 [88.83, 113.81] | 0.00 [0.00, 0.00] |

| Opponent | V11 | V12 [95% CI] | V12 − V11 [95% CI] |
|---|---:|---:|---:|
| inverse | 349.07 | 349.07 [327.34, 370.80] | 0.00 [0.00, 0.00] |
| independent | 950.35 | 950.35 [904.80, 995.91] | 0.00 [0.00, 0.00] |
| positive | 417.71 | 417.71 [396.40, 439.03] | 0.00 [0.00, 0.00] |
