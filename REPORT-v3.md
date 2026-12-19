# Third evaluation • richer public histories

**The full bot won all seven matchups. The new blueprint generalised worse on its own.** Adding history improved the full bot’s result against always-call by 86.00 bb/100. Against both new adaptive opponents the paired intervals for the full bot included zero. I found no evidence of lower exploitability.

## Held-out matches

Results in net bb/100. Brackets give marginal 95% confidence intervals. The old full policy is the second release. Both versions played the same deals, and changes use unrounded within-deal or within-session differences.

| Opponent | Old full | New full [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| Random | 685.09 | 685.09 [667.79, 702.39] | 0.00 [0, 0] |
| Always-call | 1779.53 | 1865.53 [1849.22, 1881.84] | 86.00 [78.95, 93.04] |
| Always-raise | 722.73 | 722.73 [702.83, 742.63] | 0.00 [0, 0] |
| Tight-aggressive | 61.11 | 60.97 [55.76, 66.19] | −0.13 [−2.26, 1.99] |
| Equity | 213.39 | 213.66 [204.14, 223.18] | 0.28 [−4.40, 4.95] |
| Frequency tracker | 164.36 | 165.20 [156.97, 173.44] | 0.85 [−3.87, 5.57] |
| UCB bandit | 111.89 | 113.35 [104.88, 121.82] | 1.46 [−6.47, 9.40] |

The frequent-raiser gate selected the first release on every random and always-raise pair, giving identical scores. It never selected that path in the other five matchups.

| Opponent | Old blueprint | New blueprint | New range policy + solve | New full |
|---|---:|---:|---:|---:|
| Random | 610.17 | 587.98 | 387.39 | 685.09 |
| Always-call | 498.85 | 505.55 | 1357.13 | 1865.53 |
| Always-raise | 391.96 | 409.18 | 433.36 | 722.73 |
| Tight-aggressive | −88.88 | −96.27 | 18.78 | 60.97 |
| Equity | −38.95 | −95.86 | 74.42 | 213.66 |
| Frequency tracker | −86.21 | −142.20 | 81.74 | 165.20 |
| UCB bandit | −78.42 | −100.90 | 64.61 | 113.35 |

The raw blueprint lost 55.99 [−65.90, −46.07] relative to its predecessor against the tracker and 22.48 [−32.03, −12.93] against the bandit. A separate [direct duel](duel.csv) gave the new blueprint +0.41 [−13.06, 13.88] over 100,000 pairs. The unassisted checkpoint has no demonstrated overall advantage. Full intervals are in [generalisation.csv](generalisation.csv).

## Training and evaluation design

- Four workers completed five epochs of 160,000 external-sampling iterations, each iteration traversing for both players. The previous average initialized regrets and supplied 25 effective prior visits per supported row. Public history distinguishes limped, singly raised and reraised pots, preflop aggressor, previous-street aggressor and repeated current-street raises. Training visited 22,524 rows versus 7,107 previously. The abstraction still merges histories, including earlier postflop streets. There was one retraining seed schedule. Additional training, initialization and history changes are confounded.
- The new policy supplies root and within-street response priors. Next-street leaf estimates and the high-raise fallback retain the original checkpoint. Fixed-work settings stayed unchanged. A run with history_blueprint=False selects the second release.
- The main evaluation used seven opponents × five variants × 100,000 duplicate pairs, or 7 million scored hands. Static opponents used fresh seeds beginning at 200,000,000 and frozen 2,000-hand pilots beginning at 210,000,000. Static intervals use the pair mean as one observation.
- The two previously unseen opponents were implemented after the checkpoint was trained. The tracker adjusts bluffing, calls and value thresholds to smoothed public frequencies. The bandit uses UCB to select among four styles from its own bounded pair returns. Both players update after each complete pair. Each policy starts from zero observations in 200 independent sessions of 500 pairs per opponent, with separate seed blocks beginning at 220,000,000. Intervals use 1.96 standard errors across session means. Pairing matches deals and initial conditions, and each policy induces its own subsequent learning trajectory.
- In an exploratory [early versus late comparison](dynamics.csv), the new full bot gained 46.65 [19.70, 73.60] against the tracker and 44.08 [22.02, 66.14] against the bandit comparing the last and first 100 pairs of each session. Both sides learned, so this does not isolate the cause. Intervals exclude training-seed uncertainty and have no multiple-comparison correction.

## Exploitability checks

Positive figures here are winnings **for the responding opponent**. A profitable, implementable response shows a weakness. These estimates do not provide an upper bound on true best-response value.

1. **Correction.** The first release’s Hold’em probe scored the fixed player’s accumulated average by mistake. I corrected the legacy diagnostic and built [new response tests](probes.csv) with responder-only strategy accumulation. Two 100,000-iteration responses per checkpoint were each scored on 100,000 new pairs against both blueprints. Responders averaged −37.88 [−50.76, −25.01] against the old target and −63.77 [−76.24, −51.31] against the new one. The probes were weak. Negative returns cannot establish safety.
2. **Restricted response search.** I selected among TAG, equity and eight parameterized betting policies on 4,000 pairs per candidate and target. I scored the selected responses on 100,000 disjoint pairs per target. TAG earned 90.90 [81.55, 100.24] against the old blueprint. Equity earned 101.06 [88.49, 113.62] against the new one. The change of +10.16 [−4.71, 25.03] is inconclusive.
3. **Full-policy weakness.** Style 5 earned 86.81 [77.06, 96.56] against both full bots. In its pilot it raised in 550 of 1,669 preflop opportunities, triggering the same fallback. It opens at 50% estimated equity, reraises at 68% and uses 40%-pot sizing. The selected policy’s gain applies to the frozen calibration protocol. An online model could switch strategies mid-session. See [restricted.csv](restricted.csv).

## Recommendation

Keep both checkpoints available. Use the full stack for the tested ladder. For the next experiment, replace the all-or-nothing frequent-raiser switch with a strategy conditioned on observed sizing and re-raise rates. Reserve new opponent families for that experiment. The current tests expose a shared vulnerability that additional training of the unused branch cannot resolve.

