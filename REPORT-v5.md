# Fifth evaluation · Training against an updating solver

**V5 beat all six trained adversaries and two of three unseen styles.** Both V4 and V5 lost to an opponent that left a few chips behind when betting for value. A second, independent test confirmed that weakness. V5 has no demonstrated equilibrium guarantee.

## Training and the policy change

I trained three adversaries directly against the previous full solver, then froze a revised defense and trained three more from scratch against it. Each candidate faced the same mode 2 decision function used in fixed-work play. This includes history-aware blueprint lookups, conditional ranges, postflop subgame solving, exploit adjustments and opponent statistics updated after each duplicate pair. A replay test compared every statistics counter to the public observe method.

Cross-entropy search varied 16 parameters including thresholds for calls, raises and shoves, bet sizes, early and late bluff rates and when to switch. Each search ran six generations of 16 candidates, keeping four elites and scoring realized profit over 500 pairs per candidate. Candidates shared deals within a generation. Each search then scored 13 archived policies on 3,000 separate pairs each. That totals 576,000 training hands and 468,000 validation hands. Only the selected six policies reached the attack matrix.

Against the first three adversaries on 5,000 development pairs each, V4 scored −83.02, −82.77 and −92.30 bb/100. V5 scored +18.15, +34.25 and +63.22. I retained history.npz and changed how mode 2 handles an all-in costing at least 25 bb to call. V5 tracks shove opportunities and shoves separately by street and re-raise status, using a 9% prior with weight 18. Preflop it compares blocker-adjusted range equity with pot odds. Postflop it uses a heuristic threshold and 64 equity samples. The final blend uses 94% of that decision and 6% of the prior policy. This can exceed the earlier exploit adjustment's 0.18 probability cap.

## Fresh ladder

All figures are bot winnings in bb/100 unless stated otherwise. Blueprint uses history.npz alone. Solve adds solving with population priors. V4 and V5 are the full bots. The last three opponents were defined after training. Blocker uses ace blockers and check-raises. Switchback changes aggression every quarter-session and adapts bluffs to observed folds. Near-all-in bets 95% of the chips remaining above the current commitment for value.

| Opponent | Blueprint | Solve | V4 | V5 [95% CI] | V5 − V4 [95% CI] |
|---|---:|---:|---:|---:|---:|
| random | 610.02 | 497.72 | 722.05 | 720.19 [705.18, 735.20] | −1.86 [−3.50, −0.23] |
| call | 491.13 | 1348.48 | 1801.30 | 1801.30 [1783.58, 1819.03] | 0.00 [0.00, 0.00] |
| raise | 428.91 | 632.90 | 1047.72 | 1038.53 [1018.25, 1058.82] | −9.18 [−14.09, −4.27] |
| TAG | −93.21 | 15.35 | 52.57 | 52.21 [46.59, 57.83] | −0.36 [−1.09, 0.37] |
| equity | −91.65 | 66.82 | 195.96 | 194.76 [185.29, 204.24] | −1.20 [−3.38, 0.98] |
| tracker | −131.70 | 68.54 | 172.35 | 172.20 [163.42, 180.99] | −0.15 [−1.39, 1.10] |
| bandit | −98.63 | 57.11 | 115.88 | 119.23 [111.04, 127.41] | 3.35 [−1.69, 8.38] |
| blocker | −91.13 | −4.78 | 33.71 | 37.27 [29.62, 44.92] | 3.56 [1.77, 5.35] |
| switchback | −9.73 | 92.11 | 118.23 | 143.01 [134.99, 151.03] | 24.78 [15.43, 34.13] |
| near-all-in | −103.01 | −2.57 | −10.87 | −10.87 [−19.36, −2.39] | 0.00 [0.00, 0.00] |

V5 improved against blocker and switchback. It gave up some profit against random and always-raise. The paired TAG interval includes zero. The near-all-in opponent keeps raising open, bypassing the new all-in decision. V4 and V5 recorded identical scores against it. I left the policy frozen after seeing this result.

## Direct attacks

The first number in each name is the version targeted in training. All six opponents use the same fresh deals. The final three are new attacks optimized after the defense was frozen. Their positive validation profits as attackers did not persist on the much larger test set.

| Opponent | V4 | V5 [95% CI] | V5 − V4 [95% CI] |
|---|---:|---:|---:|
| trained-4-0 | −70.50 | 28.28 [22.52, 34.04] | 98.78 [92.77, 104.79] |
| trained-4-1 | −66.73 | 45.70 [39.90, 51.50] | 112.43 [104.55, 120.30] |
| trained-4-2 | −87.91 | 52.45 [46.15, 58.76] | 140.36 [131.78, 148.94] |
| trained-5-0 | −18.77 | 7.80 [2.22, 13.38] | 26.57 [23.39, 29.75] |
| trained-5-1 | −36.25 | 11.05 [5.57, 16.52] | 47.30 [43.10, 51.50] |
| trained-5-2 | −28.70 | 36.67 [30.21, 43.13] | 65.37 [60.29, 70.46] |

## Effect of learning

I replayed 1.8 million hands with V5's public statistics frozen at their initial values. All other logic stayed active, including opponent adaptation. The gain measures the effect of enabling updates under each opponent's own response to the bot.

| Opponent | Frozen | Updating | Gain [95% CI] |
|---|---:|---:|---:|
| blocker | −1.25 | 37.27 | 38.52 [30.31, 46.73] |
| switchback | 110.45 | 143.01 | 32.56 [23.23, 41.88] |
| near-all-in | −2.57 | −10.87 | −8.30 [−17.67, 1.06] |
| trained-4-0 | 24.16 | 28.28 | 4.12 [−3.48, 11.73] |
| trained-4-1 | 50.54 | 45.70 | −4.84 [−12.17, 2.48] |
| trained-4-2 | 51.43 | 52.45 | 1.02 [−6.83, 8.88] |
| trained-5-0 | 1.27 | 7.80 | 6.53 [0.62, 12.45] |
| trained-5-1 | 7.42 | 11.05 | 3.63 [−2.71, 9.96] |
| trained-5-2 | 37.57 | 36.67 | −0.91 [−7.77, 5.96] |

Updating helped clearly against the blocker and switching opponents. Five of the six trained opponents had paired intervals spanning zero. Even with statistics frozen, V5 beat the three original attackers. The shove decision itself accounts for much of the reversal.

## Restricted response tests

Here **positive means the opponent won**. For each target and family, select the most profitable candidate on 4,000 pairs and score it independently on 100,000 new pairs. The six trained policies, ten fixed strategies and three unseen styles were evaluated as separate families. The historical style 5 is also replayed for continuity.

| Response family | Against V4 [95% CI] | Against V5 [95% CI] |
|---|---:|---:|
| Fixed, style 4 | −22.16 [−27.86, −16.46] | −22.93 [−28.68, −17.19] |
| Trained, different winners | +83.48 [74.88, 92.08] | −16.98 [−22.38, −11.57] |
| Unseen, near-all-in | +12.29 [4.49, 20.09] | +12.29 [4.49, 20.09] |
| Historical style 5 | −85.42 [−92.86, −77.99] | −85.02 [−92.55, −77.49] |

The selected trained response changed from trained-4-2 to trained-5-1. The paired change in responder profit was −100.45 [−110.75, −90.16]. This compares two selected policies. Search can miss stronger responses. The near-all-in win is evidence of a profitable attack under this session protocol. These experiments provide no upper bound on exploitability.

Separately, two 100,000-step blueprint response fits per target produced mean responder scores of −50.18 against history.npz and −25.45 against arena.npz. The experimental blueprint lost 19.58 bb/100 [5.69, 33.47] in the direct duel. I caught a seed mismatch in the first scoring pass, discarded those scores and rescored the new fits on fresh deals. These diagnostics exclude the live solver.

## Measurement and reproduction

Every ladder and attack matchup used 100,000 duplicate pairs, swapping seats on the same cards. The ten-opponent ladder covered 8 million hands across four modes. The attack matrix added 2.4 million hands across two modes. Each matchup began 200 independent sessions of 500 pairs with empty statistics, including against static opponents. Both legs finished before any updates. The 95% intervals use the mean ± 1.96 standard errors across sessions, pairing differences before aggregation. Intervals are pointwise and conditional on the selected policies. They omit training-seed uncertainty. Use the contemporaneous V4 results for comparison because the earlier evaluation used calibration pilots.

Fixed work used 32 sampled worlds and 12 local iterations for postflop solving. A separate 24-hand smoke test of the one-second API had 23 postflop decisions averaging 1.003 seconds, maximum 1.038 seconds. Timed sampling can change play. The large-scale results apply only to fixed work.

Fresh seed ranges start at 800000000 for the ladder, 820000000 for the attacks, 560000000 for restricted selection, 750000000 for its test, 620000000 for blueprint responses and 650000000 for the duel. See [README](README.md) for commands and raw array layouts. The [previous report](REPORT-v4.md) documents the prior model.

All 58 tests passed. The tests replay the search winners, sample sessions from the result archives and check the ladder, attack and learning intervals. The training loop and public API agreed on every opponent statistic in a 128-hand replay.

**Next experiment** — model commitment fraction and remaining stack continuously, including the option to raise the last few chips. Train opponents that can choose this fraction and reserve new sizing patterns and deals for testing. Check that any fix preserves performance against ordinary raises and loose opponents.
