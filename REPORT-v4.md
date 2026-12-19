# Fourth evaluation • conditioning on opponent raises

**The new default reversed the previous exploit.** After a separate calibration pilot, the previous bot lost 93.33 bb/100 to style 5. The new default won 104.87 [97.60, 112.15] on the same deals. When both bots started with empty statistics in a separate online test, the new default gained 90.64 [79.93, 101.35] over its predecessor.

I retained the third release’s history checkpoint and replaced its frequent-raiser fallback. Adversarial training produced a separate checkpoint. I left that checkpoint optional after its standalone losses and response tests. The default was selected using these diagnostics, so additional independent tests are warranted.

## Main ladder

Net bb/100, with 95% intervals for the default and its paired gain. All three columns use full solvers and opponent models. “Experimental” uses the same new range model with the adversarial checkpoint.

| Opponent | Previous | Default [95% CI] | Paired gain [95% CI] | Experimental |
|---|---:|---:|---:|---:|
| Random | 690.04 | 807.64 [792.17, 823.12] | 117.61 [97.01, 138.20] | 808.42 |
| Always-call | 1856.17 | 1856.05 [1839.84, 1872.25] | −0.12 [−2.32, 2.08] | 1877.17 |
| Always-raise | 719.92 | 1121.33 [1101.27, 1141.40] | 401.41 [382.85, 419.97] | 1125.91 |
| TAG | 55.59 | 56.13 [50.65, 61.61] | 0.54 [−2.01, 3.09] | 55.46 |
| Equity | 217.06 | 223.59 [213.98, 233.20] | 6.53 [1.82, 11.24] | 224.33 |
| Frequency tracker | 167.24 | 166.57 [158.60, 174.54] | −0.67 [−4.43, 3.09] | 163.99 |
| UCB bandit | 100.67 | 105.93 [98.82, 113.05] | 5.26 [−2.67, 13.19] | 100.81 |

The clear gains were against random and always-raise. The smaller equity gain also excluded zero before correction for multiple comparisons. Neither adaptive matchup established improvement. See [all 84 rows](arena-ladder.csv) for both blueprints, the solver comparison and paired differences. The CSV calls the default `range-only`, the previous full bot `v3-full` and the experimental bot `v4-full`.

## What changed

The live bot maintains separate opportunities for an opening bet and a re-raise on each street. It records size relative to the pot after calling, counts three size bands, and separately measures overbets beyond twice the pot. Rates are shrunk toward defaults using 40 prior observations. The frequencies, latest observed sizing and raise order adjust the likely preflop strength bands and weights of compatible postflop samples. The same solver runs against all opponents. Preflop decisions and the final exploit adjustment also use those statistics. Gains therefore measure the combined policy change. The 0.18 probability-transfer cap applies only to the final adjustment.

Two rounds of adversarial self-play ran 256,000 external-sampling iterations. Each round trained two responding policies against a frozen champion. Two counterstrategies then trained against a behavioral mixture of the champion and the accumulated responses. Each round moved the champion 12% toward the averaged counterstrategy. The experiment targets the abstract blueprint, so the attacker never trains directly against the live range model.

The candidate blueprint lost **29.90 bb/100** [15.94, 43.85] to the previous blueprint in a direct 100,000-pair duel. It also performed worse on its own against both adaptive opponents. With solving and modelling enabled it gained 21.13 [16.39, 25.86] over the default against always-call but lost 2.78 [0.85, 4.71] against style 5. Use `Bot(adversarial=True)` to reproduce the experiment.

## Exploitability evidence

- **Restricted search.** Each target faced ten candidates on 4,000 selection pairs each. The selected opponent played another 100,000 disjoint pairs. The previous full bot’s selected opponent gained 93.33 [83.59, 103.07]. The new default’s selected opponent, style 4, lost 38.76 [33.17, 44.35]. The old exploit was also retested directly against each full policy. See [restricted results](arena-restricted.csv). The search is limited and its chosen opponent can be suboptimal.
- **Cold start.** In 200 independent sessions of 500 duplicate pairs, the default scored 87.15 [79.90, 94.41] against style 5, compared with −3.48 [−14.10, 7.13] previously. The default averaged 57.86 in the first 100 pairs and 102.73 in the final 100. The previous bot went from 42.14 to −39.89. See [online results](arena-online.csv).
- **Blueprint probes.** Two 100,000-iteration responses per target were tested on fresh duplicate deals. They averaged −57.64 against the original history blueprint and −20.46 against the experimental blueprint. Both failed to profit. The fixed library, however, found responses earning 99.91 and 191.21 respectively. See [learned responses and duel](arena-probes.csv). These results show why the learned probes alone are unreliable.

A losing responder supplies no useful upper bound on exploitability. Exact best-response values remain unknown. The previous [third evaluation](REPORT-v3.md) identified style 5, so it was a known development target. Deals were fresh, but the opponent families were familiar. Future validation should include unseen sizing distributions, opponents that change strategy mid-session and adversaries trained directly against the full solver.

## Protocol and verification

Seven opponents × six variants × 100,000 duplicate pairs × two seats gave **8.4 million scored ladder hands**. Fixed-work postflop decisions used 32 worlds and 12 local iterations. Static players shared a separate 2,000-hand calibration pilot per opponent. Adaptive runs reset statistics each session and updated both sides only after each pair. Intervals use 1.96 standard errors across duplicate means or across session means for adaptive and cold-start runs. They are marginal, conditional on one training schedule, and exclude pilot uncertainty. Paired gains use unrounded values.

Seeds are in config.json under v4. Development, final ladder, adaptive sessions, response training, response selection, holdout, direct duel and cold-start seeds are disjoint. All 50 tests passed, including duplicate replays, independent interval checks, checkpoint normalization and testing the deployed default. One warmed off-tree flop input averaged 185 µs over 2,000 fixed-work decisions during concurrent evaluation. A timed decision took 1.001 seconds on a one-second budget.

