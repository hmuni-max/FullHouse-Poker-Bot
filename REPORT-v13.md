# FullHouse V13 · Playing through repeated changes

**V13 gained +39.55 [+36.55, +42.56] bb/100 against six opponents trained on V12.** The independent replication measured +40.67 [+37.64, +43.69] bb/100. Against six new opponents trained specifically on the frozen V13 bot, it gained +21.08 [+18.92, +23.23] bb/100 over V12.

[Open the interactive comparison](cycle-results.html) · [Reproduce V13](README.md) · [V12 report](REPORT-v12.md)

![Paired change in bb per 100 hands](cycle-summary.svg)

## How the opponents fooled V12

The six V12 challengers switched 5–13 times per 500-pair session. Each can bluff often, then bet mainly for value while still occasionally raising with a weak hand. These raises can keep V12’s extra calls active. In the initial diagnostic, `v12-response-0` cost V12 57.01 bb/100 during value periods. V12 earned 83.47 bb/100 less in those periods than V10, which lacked the extra bluff catches. [Diagnostic by phase](cycle-diagnosis.csv)

V13 tracks opening bets and raises separately. It compares nearby bet sizes and learns which sizes have led to weak hands at public showdowns or folds to raises. It reduces speculative calls sooner when the evidence weakens. Against repeated weak bets, it can counter with a small raise. In small pots it can replace some shoves and checks with cheaper bets.

On a 10,000-pair development sample per opponent, enabling the small bets improved average profit against the six repeated switchers by 20.28 [15.97, 24.59] bb/100. A separate 20,000-pair check favored the combined update in all 18 recent matchups. The final tests use different deals. [Development comparison](cycle-dev.csv) · [Candidate check](cycle-check.csv)

## Main results

Net bb per 100 hands from the bot’s perspective. Each matchup uses the same cards for V12 and V13. Group averages give equal weight to each opponent. The two phase rows split the repeated-switch group and have different numbers of hands.

| Opponent group | V12 | V13 | Paired change [95% CI] |
|---|---:|---:|---:|
| Six repeated switchers | −9.15 | +30.40 | +39.55 [+36.55, +42.56] |
| During bluff periods | +16.21 | +37.93 | +21.72 [+17.58, +25.86] |
| During value periods | −22.74 | +24.29 | +47.04 [+43.31, +50.76] |
| Six single-switch attackers | +22.16 | +49.20 | +27.04 [+24.63, +29.45] |
| Six persistent attackers | +28.12 | +82.61 | +54.48 [+51.72, +57.24] |
| Other 27 earlier attackers | +65.22 | +65.22 | 0.00 [−0.02, +0.01] |
| All 39 earlier attackers | +52.89 | +65.43 | +12.54 [+11.89, +13.19] |
| Six new V13 attackers | +12.24 | +33.32 | +21.08 [+18.92, +23.23] |

The six primary attackers each favored V13, with paired intervals above zero. The largest gain came against `v12-response-5`, where a loss of 37.60 bb/100 turned into a win of 26.15. V13 also gained during both phases when averaged across opponents. One individual value phase remained uncertain. Against `v12-response-3` the estimate was −2.03 [−9.24, +5.18] bb/100 in value periods, despite a positive whole-session result.

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| v12-response-0 | −27.33 | 27.27 [22.05, 32.48] | 54.60 [48.19, 61.00] |
| v12-response-1 | 5.91 | 44.24 [38.09, 50.39] | 38.33 [32.82, 43.83] |
| v12-response-2 | −9.34 | 38.18 [33.01, 43.36] | 47.53 [41.42, 53.63] |
| v12-response-3 | 4.10 | 16.95 [11.06, 22.84] | 12.84 [8.07, 17.62] |
| v12-response-4 | 9.35 | 29.63 [23.72, 35.53] | 20.28 [16.05, 24.51] |
| v12-response-5 | −37.60 | 26.15 [20.53, 31.77] | 63.75 [56.97, 70.54] |

[All primary matchups](cycle-attacks.csv) · [Phase breakdown](cycle-phases.csv) · [Paired group intervals](cycle-summary.csv)

## Direct search against V13

V13 was frozen before fitting six new responses. The second search allowed faster switches and more residual bluff raises. The new winners changed phases 5–23 times per 500-pair session. Five winners failed to profit even on the selection data. The sixth, `v13-response-5`, earned 2.46 bb/100 there. On 100,000 fresh pairs the same matchup returned +5.94 [−0.91, +12.80] bb/100 for V13. On a further 200,000 pairs, V13 earned +9.67 [+4.87, +14.47] with a change of +40.15 [+35.88, +44.42] relative to V12. The additional sample supports a positive edge in this matchup. The follow-up was chosen after the first test and is reported separately. [Extra evaluation](cycle-followup.csv)

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| v13-response-0 | 2.79 | 11.91 [6.92, 16.91] | 9.12 [6.15, 12.10] |
| v13-response-1 | 44.73 | 52.71 [44.63, 60.80] | 7.98 [1.74, 14.22] |
| v13-response-2 | 12.31 | 35.73 [29.69, 41.77] | 23.42 [18.79, 28.05] |
| v13-response-3 | 22.71 | 44.07 [37.66, 50.48] | 21.36 [16.39, 26.33] |
| v13-response-4 | 28.47 | 49.52 [43.93, 55.12] | 21.05 [16.28, 25.83] |
| v13-response-5 | −37.59 | 5.94 [−0.91, 12.80] | 43.53 [37.86, 49.20] |

## Reaction after one switch

The six earlier single-switch attacks expose how long a misleading history matters. For each bot, the control suppresses targeted early bluffs and keeps the late policy and cards fixed. The history effect subtracts control returns from actual returns. A negative effect indicates a cost from early bluffing. This measures all consequences of the changed history, including differences in the hands the bot reaches.

| Opponent group | V12 | V13 | Paired change [95% CI] |
|---|---:|---:|---:|
| Before the switch | +15.13 | +43.41 | +28.28 [+24.33, +32.22] |
| After the switch | +21.32 | +46.05 | +24.73 [+21.90, +27.56] |
| After the switch without early bluffs | +39.69 | +43.72 | +4.03 [+3.07, +4.98] |
| Effect of the early bluffs | −18.38 | +2.33 | +20.70 [+17.90, +23.51] |

The first 25 pairs remain difficult. V13 earned −1.27 [−12.77, +10.23] bb/100 in that window, compared with V12’s −37.22. The earlier bluffs still depressed V13’s result relative to the control in the first two windows. By pairs 51–100 the estimated effect was −0.05 [−5.84, +5.75]. Across the entire value phase the remaining effect was +2.33 [−0.17, +4.83]. A positive effect later can arise because early play also teaches the bot when small bets work. The time windows use the 275 post-switch pairs shared by all six attackers. [Control sessions](cycle-control.csv)

| Pairs since switch | V12 effect | V13 effect | Improvement [95% CI] |
|---|---:|---:|---:|
| 1–25 | −69.20 | −35.59 | +33.60 [+23.62, +43.59] |
| 26–50 | −73.79 | −19.25 | +54.54 [+44.88, +64.20] |
| 51–100 | −37.71 | −0.05 | +37.67 [+30.80, +44.54] |
| 101–150 | −18.71 | +10.47 | +29.18 [+22.67, +35.68] |
| 151–200 | −6.85 | +5.53 | +12.38 [+7.32, +17.44] |
| 201–275 | −1.14 | +10.26 | +11.39 [+6.83, +15.96] |

## Full ladder

Nine opponents produced identical score arrays. Against Blocker, only two of 100,000 pair scores changed. Its paired gain was +0.04 [−0.04, +0.13] bb/100. The 35% stack test changed by −0.01 [−0.49, +0.48]. Other stack sizes and the three sizing controls produced identical scores. Each policy played 100,000 duplicate pairs per opponent. Solve uses population priors. Both V12 and V13 learn from the opponent. [Ladder CSV with all intervals](cycle-ladder.csv)

| Opponent | Blueprint | Solve | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 605.57 | 516.02 | 888.18 | 888.18 [865.05, 911.31] | 0.00 [0.00, 0.00] |
| Always-call | 504.35 | 1356.64 | 1816.38 | 1816.38 [1801.34, 1831.41] | 0.00 [0.00, 0.00] |
| Always-raise | 410.45 | 631.37 | 1084.82 | 1084.82 [1064.55, 1105.10] | 0.00 [0.00, 0.00] |
| TAG | −96.85 | 8.22 | 54.20 | 54.20 [48.25, 60.14] | 0.00 [0.00, 0.00] |
| Equity | −99.23 | 66.30 | 206.01 | 206.01 [196.83, 215.20] | 0.00 [0.00, 0.00] |
| Tracker | −140.46 | 85.26 | 169.66 | 169.66 [161.80, 177.53] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −90.00 | 55.05 | 103.06 | 103.06 [95.98, 110.13] | 0.00 [0.00, 0.00] |
| Blocker | −79.95 | −11.57 | 52.58 | 52.63 [45.54, 59.71] | 0.04 [−0.04, 0.13] |
| Switchback | 4.01 | 90.21 | 136.32 | 136.32 [128.60, 144.04] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −89.37 | −3.82 | 114.53 | 114.53 [107.77, 121.30] | 0.00 [0.00, 0.00] |

## Previous weaknesses and replication

Against `v10-response-1`, the small regression from the last release reversed. The change was +52.75 [+46.54, +58.97] bb/100 in the primary comparison and +53.27 [+46.91, +59.62] on the second deal stream. The 27 older policies produced 25 identical sets of pair scores and two small declines. Changes were −0.02 [−0.06, +0.02] against `v9-response-2` and −0.10 [−0.41, +0.22] against `v9-response-5`. Both intervals include zero. That leaves small regressions possible.

| Opponent group | V12 | V13 | Paired change [95% CI] |
|---|---:|---:|---:|
| Repeated switches | −6.86 | +33.80 | +40.67 [+37.64, +43.69] |
| Single switch | +25.69 | +54.15 | +28.46 [+26.43, +30.49] |
| Persistent aggression | +30.38 | +84.91 | +54.53 [+52.00, +57.06] |

## Stress test

V13 earned positive mean returns in 21 of 21 settings. The lowest was +32.75 bb/100 at 50 pairs / 0%. The paired interval for improvement excluded zero in V13’s favor in 21 settings. The strongest V12 validation opponent, `v12-response-2`, was tested at seven cycle lengths and three probabilities of a residual bluff raise when eligible. At a period of 500 pairs the session covers only the first cycle. Each setting uses 25,000 matched pairs. [21 settings](cycle-stress.csv) · [Stack sizes](cycle-sweep.csv) · [Sizing controls](cycle-controls.csv)

## Method and limits

* **Search.** Each batch used six cross-entropy searches. Each search ran eight rounds of 18 policies on 500 duplicate pairs per candidate. Four elites updated the sampling distribution. Seventeen candidates per search faced 4,000 validation pairs each. The two batches together used 3.36 million simulated hands including validation. Training maximized realized profit against the full fixed-work bot with its online model active.
* **Evaluation.** The 45 primary attacks used 18 million simulated hands. The four-policy ladder used 8 million. Replication used 7.2 million. The direct V13 responses and single-switch controls used 2.4 million each. The timing sweep used 2.1 million, sizing checks 1 million and the follow-up 800,000. **41.9 million simulated hands** counts all policies and both seats, with deliberate reuse of the same deals. It excludes search and development. Both duplicate legs see the same prior models. Updates take effect after the second leg.
* **Inference.** Intervals are pointwise normal approximations using 1.96 standard errors across independent 500-pair sessions. Main and replication intervals use 200 sessions, sweeps 50 and the follow-up 400. Paired differences use unrounded scores. Opponents sharing a deal stream are averaged within each session before group intervals are calculated. The estimates omit training uncertainty and multiple-testing corrections.
* **Scope.** The bot sees public information and its own cards. The attacker sees its own cards, public actions and session progress. The six V12 policies informed development. The six V13 responses came later but use a related family. These experiments measure performance against restricted attacks. They cannot establish equilibrium play, provide an upper bound on exploitability or rule out losses against other opponents.
* **Remaining risks.** Revealed hands are selective, and folding to a raise can reflect price as well as weakness. Match lengths and missing showdown data can change learning. The inherited exploit layer can exceed the original 18% adjustment budget. The timed solver and long uninterrupted sessions may play differently. The next test should include opponents that change tactics in response to the bot’s probes, vary their timing irregularly and selectively hide showdowns.

## Verification

All 130 discovered tests passed in batches. Tests included validation winner replay, adapter consistency, legal action probabilities, hidden-card checks, seed separation, phase boundaries, score replay and paired interval checks. Ruff lint and formatting checks passed. The offline dashboard and ZIP were checked against their source files. The warm kernel benchmark on this machine took 16.01 microseconds for a flop feature, 6.97 for the baseline equity sample, 0.24 for a hand rank and 0.21 for action generation. These measurements include a draw and varied with concurrent evaluation load.

## Appendix · Replication matchups

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| v12-response-0 | −25.09 | 31.95 [26.31, 37.60] | 57.04 [50.45, 63.63] |
| v12-response-1 | 1.06 | 40.33 [33.91, 46.76] | 39.27 [32.87, 45.67] |
| v12-response-2 | −2.85 | 44.69 [38.98, 50.41] | 47.54 [41.21, 53.87] |
| v12-response-3 | 8.37 | 18.03 [12.37, 23.69] | 9.66 [5.61, 13.71] |
| v12-response-4 | 15.52 | 40.33 [34.44, 46.23] | 24.81 [20.80, 28.82] |
| v12-response-5 | −38.21 | 27.46 [22.17, 32.75] | 65.67 [59.95, 71.39] |
| v11-response-0 | 20.01 | 41.16 [35.48, 46.84] | 21.15 [17.13, 25.18] |
| v11-response-1 | 34.06 | 63.55 [57.87, 69.23] | 29.48 [24.79, 34.18] |
| v11-response-2 | 21.58 | 56.75 [51.85, 61.65] | 35.17 [30.41, 39.93] |
| v11-response-3 | 29.89 | 61.78 [56.73, 66.82] | 31.88 [27.40, 36.37] |
| v11-response-4 | 32.43 | 61.13 [55.26, 67.01] | 28.70 [24.20, 33.20] |
| v11-response-5 | 16.18 | 40.55 [35.75, 45.35] | 24.37 [20.09, 28.65] |
| v10-response-0 | 23.10 | 30.70 [24.68, 36.72] | 7.60 [3.47, 11.73] |
| v10-response-1 | 19.54 | 72.81 [64.94, 80.67] | 53.27 [46.91, 59.62] |
| v10-response-2 | 53.75 | 128.86 [120.78, 136.93] | 75.11 [68.48, 81.74] |
| v10-response-3 | 41.86 | 142.67 [133.67, 151.67] | 100.81 [94.54, 107.08] |
| v10-response-4 | 32.45 | 52.37 [46.14, 58.59] | 19.92 [14.79, 25.05] |
| v10-response-5 | 11.61 | 82.06 [75.24, 88.87] | 70.44 [65.00, 75.89] |

## Appendix · Earlier primary opponents

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| v11-response-0 | 13.94 | 38.45 [33.05, 43.85] | 24.51 [20.34, 28.69] |
| v11-response-1 | 26.68 | 57.53 [51.55, 63.52] | 30.85 [26.30, 35.40] |
| v11-response-2 | 22.16 | 51.24 [46.29, 56.19] | 29.08 [24.63, 33.54] |
| v11-response-3 | 28.51 | 57.17 [52.30, 62.04] | 28.66 [24.43, 32.89] |
| v11-response-4 | 26.08 | 55.06 [49.53, 60.59] | 28.98 [23.92, 34.05] |
| v11-response-5 | 15.63 | 35.77 [31.06, 40.49] | 20.15 [15.98, 24.32] |
| v10-response-0 | 21.48 | 30.39 [24.51, 36.28] | 8.92 [4.65, 13.18] |
| v10-response-1 | 17.92 | 70.67 [63.58, 77.77] | 52.75 [46.54, 58.97] |
| v10-response-2 | 49.32 | 127.62 [119.53, 135.72] | 78.30 [72.12, 84.48] |
| v10-response-3 | 42.38 | 140.73 [132.40, 149.06] | 98.36 [92.10, 104.62] |
| v10-response-4 | 26.11 | 46.46 [40.67, 52.25] | 20.35 [14.76, 25.94] |
| v10-response-5 | 11.54 | 79.74 [73.46, 86.03] | 68.21 [62.64, 73.77] |
| v9-response-0 | 21.89 | 21.89 [16.39, 27.40] | 0.00 [0.00, 0.00] |
| v9-response-1 | 36.85 | 36.85 [30.81, 42.89] | 0.00 [0.00, 0.00] |
| v9-response-2 | 19.92 | 19.90 [14.92, 24.88] | −0.02 [−0.06, 0.02] |
| v9-response-3 | 53.16 | 53.16 [46.43, 59.89] | 0.00 [0.00, 0.00] |
| v9-response-4 | 44.82 | 44.82 [37.04, 52.60] | 0.00 [0.00, 0.00] |
| v9-response-5 | 43.07 | 42.98 [37.31, 48.64] | −0.10 [−0.41, 0.22] |
| v9-response-6 | 39.98 | 39.98 [33.63, 46.33] | 0.00 [0.00, 0.00] |
| v9-response-7 | 42.42 | 42.42 [37.43, 47.41] | 0.00 [0.00, 0.00] |
| v7-response-1 | 118.74 | 118.74 [111.38, 126.10] | 0.00 [0.00, 0.00] |
| variable-0 | 68.08 | 68.08 [62.83, 73.32] | 0.00 [0.00, 0.00] |
| v8-response-0 | 99.37 | 99.37 [92.72, 106.03] | 0.00 [0.00, 0.00] |
| v8-response-1 | 66.41 | 66.41 [59.72, 73.09] | 0.00 [0.00, 0.00] |
| v8-response-2 | 37.05 | 37.05 [31.74, 42.37] | 0.00 [0.00, 0.00] |
| v8-response-3 | 110.30 | 110.30 [102.62, 117.97] | 0.00 [0.00, 0.00] |
| v8-response-4 | 39.89 | 39.89 [32.68, 47.10] | 0.00 [0.00, 0.00] |
| v7-response-0 | 51.85 | 51.85 [45.58, 58.13] | 0.00 [0.00, 0.00] |
| v7-response-2 | 95.00 | 95.00 [91.65, 98.35] | 0.00 [0.00, 0.00] |
| v7-alternate-2 | 124.03 | 124.03 [119.87, 128.19] | 0.00 [0.00, 0.00] |
| v7-alternate-3 | 81.04 | 81.04 [75.99, 86.10] | 0.00 [0.00, 0.00] |
| variable-1 | 82.35 | 82.35 [75.40, 89.30] | 0.00 [0.00, 0.00] |
| variable-2 | 31.61 | 31.61 [26.19, 37.04] | 0.00 [0.00, 0.00] |
| trained-4-0 | 32.44 | 32.44 [26.15, 38.72] | 0.00 [0.00, 0.00] |
| trained-4-1 | 93.12 | 93.12 [87.72, 98.53] | 0.00 [0.00, 0.00] |
| trained-4-2 | 52.06 | 52.06 [45.70, 58.42] | 0.00 [0.00, 0.00] |
| trained-5-0 | 58.46 | 58.46 [53.06, 63.87] | 0.00 [0.00, 0.00] |
| trained-5-1 | 114.80 | 114.80 [108.61, 120.98] | 0.00 [0.00, 0.00] |
| trained-5-2 | 102.26 | 102.26 [97.98, 106.54] | 0.00 [0.00, 0.00] |

## Appendix · Stress and sizing checks

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| 24 pairs / 0% | −3.03 | 44.08 [33.83, 54.34] | 47.12 [36.79, 57.44] |
| 24 pairs / 10% | 0.81 | 44.95 [33.81, 56.08] | 44.13 [32.73, 55.54] |
| 24 pairs / 20% | −0.61 | 53.81 [42.53, 65.08] | 54.41 [44.28, 64.55] |
| 50 pairs / 0% | −8.23 | 32.75 [21.07, 44.42] | 40.98 [29.02, 52.94] |
| 50 pairs / 10% | −7.29 | 39.63 [27.83, 51.42] | 46.92 [35.99, 57.85] |
| 50 pairs / 20% | −3.35 | 41.73 [29.35, 54.12] | 45.08 [32.56, 57.60] |
| 90 pairs / 0% | 1.82 | 45.32 [35.26, 55.39] | 43.50 [33.60, 53.40] |
| 90 pairs / 10% | 2.04 | 51.32 [40.91, 61.72] | 49.28 [38.88, 59.68] |
| 90 pairs / 20% | 6.12 | 62.04 [51.59, 72.48] | 55.92 [45.15, 66.69] |
| 140 pairs / 0% | −3.24 | 37.99 [27.33, 48.66] | 41.23 [30.91, 51.56] |
| 140 pairs / 10% | −3.92 | 38.19 [26.78, 49.59] | 42.11 [30.75, 53.47] |
| 140 pairs / 20% | −1.14 | 43.43 [32.09, 54.77] | 44.57 [32.33, 56.81] |
| 210 pairs / 0% | −3.18 | 44.73 [33.38, 56.09] | 47.91 [37.37, 58.45] |
| 210 pairs / 10% | −8.61 | 46.50 [35.60, 57.40] | 55.10 [44.43, 65.77] |
| 210 pairs / 20% | −3.42 | 52.23 [41.18, 63.29] | 55.66 [44.20, 67.12] |
| 300 pairs / 0% | −2.66 | 42.41 [30.41, 54.42] | 45.08 [33.88, 56.28] |
| 300 pairs / 10% | −1.88 | 45.29 [32.87, 57.71] | 47.17 [34.91, 59.43] |
| 300 pairs / 20% | 0.13 | 52.12 [39.77, 64.46] | 51.99 [40.28, 63.70] |
| 500 pairs / 0% | −0.18 | 43.19 [32.77, 53.60] | 43.36 [31.75, 54.97] |
| 500 pairs / 10% | −5.65 | 44.95 [34.40, 55.50] | 50.60 [38.87, 62.33] |
| 500 pairs / 20% | −6.37 | 46.21 [35.70, 56.72] | 52.58 [40.37, 64.79] |

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 98.09 | 98.08 [83.22, 112.93] | −0.01 [−0.49, 0.48] |
| 55.0% | 102.69 | 102.69 [87.62, 117.76] | 0.00 [0.00, 0.00] |
| 75.0% | 104.02 | 104.02 [88.94, 119.10] | 0.00 [0.00, 0.00] |
| 90.0% | 103.99 | 103.99 [88.27, 119.70] | 0.00 [0.00, 0.00] |
| 98.0% | 103.16 | 103.16 [87.46, 118.85] | 0.00 [0.00, 0.00] |
| 99.5% | 103.24 | 103.24 [87.87, 118.60] | 0.00 [0.00, 0.00] |
| 100.0% | 107.39 | 107.39 [92.38, 122.41] | 0.00 [0.00, 0.00] |

| Opponent | V12 | V13 [95% CI] | V13 − V12 [95% CI] |
|---|---:|---:|---:|
| inverse | 339.76 | 339.76 [316.34, 363.18] | 0.00 [0.00, 0.00] |
| independent | 880.19 | 880.19 [824.20, 936.18] | 0.00 [0.00, 0.00] |
| positive | 416.69 | 416.69 [394.59, 438.79] | 0.00 [0.00, 0.00] |
