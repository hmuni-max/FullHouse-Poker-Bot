# V11 · Catching adaptive overbet bluffs

**Four new opponents beat V10. V11 beat all six.** Against the strongest attacker by validation profit, v10-response-3, the return went from −65.97 to +40.33 bb/100 on fresh deals. The gain was +106.29 bb/100 with a paired 95% confidence interval of [101.20, 111.38].

[Explore the seven result panels](catch-results.html) · [Run the experiments](README.md) · [Review V10](REPORT-v10.md)

## The new opponents

Each attacker played the full fixed-work V10 policy, including opponent-model updates. The attacks could vary overbet size, bluff rates by street and situation, early versus late behavior, and how sharply to react to observed folds. They had their own cards and public action histories. The six winners were fixed before V11 development. The main attack test used 100,000 duplicate pairs per matchup.

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| v10-response-0 | 7.71 | 19.51 [13.67, 25.35] | 11.80 [8.46, 15.13] |
| v10-response-1 | −23.61 | 15.48 [8.39, 22.57] | 39.10 [34.02, 44.18] |
| v10-response-2 | −24.55 | 46.65 [39.69, 53.61] | 71.20 [66.21, 76.20] |
| v10-response-3 | −65.97 | 40.33 [34.23, 46.42] | 106.29 [101.20, 111.38] |
| v10-response-4 | 21.44 | 27.67 [21.10, 34.23] | 6.22 [0.65, 11.80] |
| v10-response-5 | −35.05 | 7.62 [1.62, 13.63] | 42.67 [38.41, 46.93] |

All scores are net big blinds per 100 hands from the bot’s perspective. Differences use matched session means before rounding. The narrowest V11 win was +7.62 [1.62, 13.63] against v10-response-5.

## Did V10’s folding rule cause the losses?

I disabled the V10 guard and replayed the six new opponents on the same deals. All four opponents that beat V10 significantly reduced the bot’s return when the guard was enabled. The largest decrease was 124.25 bb/100 against v10-response-3. V11 recovered most of this gap, although it still earned 17.96 less than V9 [−24.30, −11.62] on that matchup. Keeping V10’s value defense matters against the older attacks shown below.

| Opponent | V9 | V10 [95% CI] | V10 − V9 [95% CI] |
|---|---:|---:|---:|
| v10-response-0 | 7.67 | 7.71 [2.23, 13.19] | 0.05 [−6.55, 6.64] |
| v10-response-1 | −0.08 | −23.61 [−29.37, −17.85] | −23.54 [−30.34, −16.73] |
| v10-response-2 | 50.91 | −24.55 [−30.49, −18.61] | −75.47 [−81.98, −68.96] |
| v10-response-3 | 58.29 | −65.97 [−71.54, −60.39] | −124.25 [−130.16, −118.35] |
| v10-response-4 | 25.01 | 21.44 [16.59, 26.29] | −3.57 [−9.79, 2.66] |
| v10-response-5 | 7.36 | −35.05 [−40.12, −29.98] | −42.41 [−47.92, −36.89] |

## What V11 changes

V11 looks for repeated postflop overbets that leave much of the stack behind. It also checks how often the opponent uses them as raises and whether oversized betting is common before the flop. This is evidence about how the opponent bets. The bot never sees the opponent’s actual bluff probability.

When the evidence is strong, V11 redirects some of V10’s added fold probability. It blends the solver’s earlier decision with a call based on pot odds, a street-specific margin and estimated hand strength. Stronger hands can raise when the opponent has repeatedly folded to postflop shoves. V10’s premium-hand response stays in place. The [README](README.md) describes the adjustment and version switches. The full set of thresholds is in the catch section of config.json.

### Decision replay

The [action audit](catch-decisions.csv) reproduced all 120,000 development pair scores. It counted responses to postflop bets of at least 1.5 pots committing 19–40% of the remaining stack. The two versions reach different decision counts because earlier actions change later play.

| Adversary | V10 fold % | V11 fold % | V10 calls | V11 calls | V10 raises | V11 raises |
|---|---:|---:|---:|---:|---:|---:|
| v10-response-0 | 93.33 | 84.19 | 142 | 287 | 70 | 211 |
| v10-response-1 | 94.16 | 75.65 | 139 | 456 | 64 | 355 |
| v10-response-2 | 94.92 | 70.0 | 131 | 609 | 66 | 465 |
| v10-response-3 | 93.37 | 69.02 | 186 | 705 | 85 | 455 |
| v10-response-4 | 93.35 | 78.66 | 186 | 506 | 89 | 325 |
| v10-response-5 | 94.01 | 68.76 | 103 | 340 | 24 | 261 |

Against v10-response-3, the fresh evaluation gain was 0.00 bb/100 in the first 50 pairs of each session, 15.59 in pairs 51–150 and 147.39 in pairs 151–500. These are descriptive segments. The attacker changes its bluff frequencies during each session, and the bot needs time to gather observations.

### Bluff sensitivity

![Net bb per 100 hands against six levels of bluffing](catch-summary.svg)

After freezing V11 I varied the strongest validation attacker’s bluff frequencies and response to public folds together. Value thresholds and sizes stayed fixed. The multipliers are settings, not observed bluff percentages. With this bluff mechanism disabled all 25,000 pair scores matched. V10 began losing at the 0.50× setting. V11 remained profitable across these six tests.

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| 0.00x | 31.55 | 31.55 [22.56, 40.54] | 0.00 [0.00, 0.00] |
| 0.25x | 15.21 | 15.38 [5.16, 25.61] | 0.17 [−0.07, 0.42] |
| 0.50x | −12.07 | 11.99 [1.55, 22.44] | 24.06 [16.58, 31.55] |
| 0.75x | −40.05 | 42.05 [30.37, 53.72] | 82.09 [73.04, 91.15] |
| 1.00x | −57.81 | 52.20 [39.21, 65.18] | 110.01 [98.33, 121.69] |
| 1.25x | −67.30 | 65.52 [53.23, 77.82] | 132.82 [120.69, 144.96] |

## Fresh full ladder

Every duplicate pair earned exactly the same amount for V10 and V11 on this ladder. The paid blinds are 0.5 and 1 bb. Each player starts with 100 bb and there is no rake. Each row compares four policies across 100,000 duplicate pairs each.

| Opponent | Blueprint | Solve | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 611.05 | 514.82 | 889.14 | 889.14 [864.67, 913.62] | 0.00 [0.00, 0.00] |
| Always-call | 492.26 | 1352.72 | 1820.43 | 1820.43 [1803.94, 1836.93] | 0.00 [0.00, 0.00] |
| Always-raise | 407.10 | 617.67 | 1077.87 | 1077.87 [1058.22, 1097.51] | 0.00 [0.00, 0.00] |
| TAG | −93.18 | 5.12 | 50.25 | 50.25 [45.10, 55.40] | 0.00 [0.00, 0.00] |
| Equity | −108.97 | 66.86 | 206.21 | 206.21 [197.22, 215.21] | 0.00 [0.00, 0.00] |
| Tracker | −141.41 | 73.23 | 162.84 | 162.84 [154.65, 171.04] | 0.00 [0.00, 0.00] |
| Adaptive bandit | −99.67 | 49.12 | 104.93 | 104.93 [97.78, 112.09] | 0.00 [0.00, 0.00] |
| Blocker | −96.24 | −13.45 | 51.46 | 51.46 [43.61, 59.31] | 0.00 [0.00, 0.00] |
| Switchback | 2.52 | 97.11 | 136.57 | 136.57 [129.03, 144.11] | 0.00 [0.00, 0.00] |
| Near-all-in (95%) | −102.25 | −9.02 | 111.90 | 111.90 [105.49, 118.31] | 0.00 [0.00, 0.00] |

## Historical attacks

Of 2.7 million paired results against the 27 previous opponents, only two differed. The paired confidence intervals for both changes include zero. Every V11 result in the [33-opponent attack panel](catch-attacks.csv) has a positive pointwise 95% lower bound.

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| v9-response-0 | 21.98 | 21.98 [16.63, 27.33] | 0.00 [0.00, 0.00] |
| v9-response-1 | 35.61 | 35.61 [29.58, 41.63] | 0.00 [0.00, 0.00] |
| v9-response-2 | 20.83 | 20.81 [15.80, 25.81] | −0.02 [−0.06, 0.02] |
| v9-response-3 | 55.35 | 55.35 [48.12, 62.58] | 0.00 [0.00, 0.00] |
| v9-response-4 | 42.81 | 42.81 [35.06, 50.57] | 0.00 [0.00, 0.00] |
| v9-response-5 | 41.26 | 41.26 [35.48, 47.04] | 0.00 [0.00, 0.00] |
| v9-response-6 | 30.16 | 30.16 [24.01, 36.31] | 0.00 [0.00, 0.00] |
| v9-response-7 | 39.65 | 39.63 [35.11, 44.16] | −0.01 [−0.04, 0.01] |
| v7-response-1 | 113.39 | 113.39 [106.09, 120.70] | 0.00 [0.00, 0.00] |
| variable-0 | 65.87 | 65.87 [60.21, 71.52] | 0.00 [0.00, 0.00] |
| v8-response-0 | 90.51 | 90.51 [83.77, 97.25] | 0.00 [0.00, 0.00] |
| v8-response-1 | 56.51 | 56.51 [50.32, 62.71] | 0.00 [0.00, 0.00] |
| v8-response-2 | 38.65 | 38.65 [33.39, 43.91] | 0.00 [0.00, 0.00] |
| v8-response-3 | 109.33 | 109.33 [101.36, 117.30] | 0.00 [0.00, 0.00] |
| v8-response-4 | 33.07 | 33.07 [26.05, 40.08] | 0.00 [0.00, 0.00] |
| v7-response-0 | 55.82 | 55.82 [49.66, 61.98] | 0.00 [0.00, 0.00] |
| v7-response-2 | 92.58 | 92.58 [89.45, 95.70] | 0.00 [0.00, 0.00] |
| v7-alternate-2 | 126.01 | 126.01 [122.31, 129.72] | 0.00 [0.00, 0.00] |
| v7-alternate-3 | 78.62 | 78.62 [73.83, 83.42] | 0.00 [0.00, 0.00] |
| variable-1 | 74.80 | 74.80 [68.59, 81.02] | 0.00 [0.00, 0.00] |
| variable-2 | 28.80 | 28.80 [23.66, 33.95] | 0.00 [0.00, 0.00] |
| trained-4-0 | 28.76 | 28.76 [23.27, 34.25] | 0.00 [0.00, 0.00] |
| trained-4-1 | 94.85 | 94.85 [88.80, 100.90] | 0.00 [0.00, 0.00] |
| trained-4-2 | 47.34 | 47.34 [41.34, 53.35] | 0.00 [0.00, 0.00] |
| trained-5-0 | 58.04 | 58.04 [52.97, 63.11] | 0.00 [0.00, 0.00] |
| trained-5-1 | 112.52 | 112.52 [106.24, 118.80] | 0.00 [0.00, 0.00] |
| trained-5-2 | 102.36 | 102.36 [98.19, 106.53] | 0.00 [0.00, 0.00] |

## Independent replication

The [replication](catch-replication.csv) used a different set of 100,000 duplicate pairs per policy and opponent. It initially covered the two leading validation attackers and five historical priorities. I extended it to include the remaining four new opponents after the first test. All six newly trained attackers lost to V11 again.

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| v10-response-0 | 8.84 | 17.36 [11.77, 22.94] | 8.51 [5.12, 11.90] |
| v10-response-1 | −20.43 | 12.58 [5.80, 19.35] | 33.00 [28.01, 37.99] |
| v10-response-2 | −27.21 | 41.17 [33.66, 48.67] | 68.38 [63.45, 73.31] |
| v10-response-3 | −66.09 | 38.53 [31.72, 45.34] | 104.62 [99.27, 109.96] |
| v10-response-4 | 20.68 | 27.31 [20.81, 33.81] | 6.62 [0.84, 12.41] |
| v10-response-5 | −31.74 | 13.30 [7.33, 19.27] | 45.04 [40.51, 49.57] |
| v9-response-2 | 20.70 | 20.70 [16.19, 25.21] | 0.00 [0.00, 0.00] |
| v9-response-5 | 38.98 | 38.89 [32.88, 44.90] | −0.09 [−0.27, 0.09] |
| v7-response-1 | 114.81 | 114.81 [107.03, 122.59] | 0.00 [0.00, 0.00] |
| variable-0 | 69.34 | 69.34 [63.92, 74.76] | 0.00 [0.00, 0.00] |
| v8-response-3 | 112.66 | 112.66 [105.31, 120.00] | 0.00 [0.00, 0.00] |

## Other sizing checks

The fixed-size sweep changes the fraction of the remaining stack committed for value. The controls vary the relationship between hand strength and randomized sizing. Each comparison used 25,000 pairs per policy.

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| 35.0% | 118.26 | 118.21 [104.18, 132.24] | −0.05 [−0.15, 0.05] |
| 55.0% | 124.47 | 124.47 [111.88, 137.06] | 0.00 [0.00, 0.00] |
| 75.0% | 123.66 | 123.66 [111.08, 136.23] | 0.00 [0.00, 0.00] |
| 90.0% | 123.60 | 123.60 [111.25, 135.95] | 0.00 [0.00, 0.00] |
| 98.0% | 123.82 | 123.82 [111.43, 136.20] | 0.00 [0.00, 0.00] |
| 99.5% | 123.88 | 123.88 [111.50, 136.26] | 0.00 [0.00, 0.00] |
| 100.0% | 122.39 | 122.39 [109.87, 134.90] | 0.00 [0.00, 0.00] |

| Opponent | V10 | V11 [95% CI] | V11 − V10 [95% CI] |
|---|---:|---:|---:|
| inverse | 345.60 | 345.60 [322.70, 368.50] | 0.00 [0.00, 0.00] |
| independent | 923.33 | 923.33 [860.60, 986.05] | 0.00 [0.00, 0.00] |
| positive | 416.85 | 416.85 [390.21, 443.48] | 0.00 [0.00, 0.00] |

## Training, verification and limits

Six independent cross-entropy searches each varied 22 parameters over eight rounds. Each round tested 18 candidates on 500 pairs each and retained four elites. That used 864,000 hands. Each search evaluated 17 archived candidates on another 4,000 pairs each, for 816,000 validation hands. Five validation winners showed a profit against V10. Four of those wins held up on the main deals.

The [diagnostic](catch-diagnostic.csv) used 15,000 pairs per version per new opponent. I compared three candidates on the same development deals. The first scored −4.15 and −3.55 against v10-response-1 and v10-response-5. The second scored +0.18 and +8.06. The [selected version](catch-dev.csv) scored +17.39 and +8.61 there and then finished ahead on all six in a [second development run](catch-check.csv) of 20,000 pairs each. These results informed selection and are excluded from the final estimates.

The final evaluation used **28.4 million simulated hands**. That includes 13.2 million for attacks, 8 million for the ladder, 4.4 million for replication, 1.2 million additional V9 hands, 600,000 for bluff sensitivity and 1 million for the sizing sweep and controls. The V9 comparison reuses the V10 scores. This is a count of simulated hands across seats and policies. The number of unique deals is smaller.

Each duplicate pair plays the same cards with player identities swapped. Both sides update after the second leg. A session of 500 pairs starts with empty histories. Intervals use 1.96 standard errors across independent session means, with 200 sessions in the main tests and 50 in the smaller sweeps. Opponents share deals within the attack panel. Intervals are pointwise and omit training and model-selection uncertainty. The measurements apply to fixed-work solving with public showdown information.

**Verification.** All 104 tests passed in two batches. They include validation winner replays, checks that the public bot and simulated observer agree, and final session replays. The score audit independently recomputed 329 estimates and intervals from the raw results. Ruff passed lint and formatting checks on all 113 Python files.

**Limitations.** The six attackers were available during development and trained against V10. The fresh tests establish performance on new cards against these strategies. They cannot establish a Nash equilibrium, exact exploitability or robustness against adversaries trained directly on V11. A patient opponent may mimic a bluffer and then change strategy. The adjustment can redirect up to 98% of the guard’s added fold weight, exceeding the original 18% adjustment limit. It estimates equity against a random hand and pools postflop folds to shoves across situations. The next experiment should test opponents that switch from bluffing to value betting in response to observed calls.
