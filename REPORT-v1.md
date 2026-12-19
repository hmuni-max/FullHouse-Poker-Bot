> Correction from the third evaluation. Disregard the numerical Hold’em response results in section 4. The old diagnostic evaluated the fixed strategy instead of the responder. See REPORT.md for corrected tests.

# Heads-up Hold’em evaluation

The full bot beat four scripted opponents on held-out deals. Its result against tight-aggressive play was slightly negative with an interval spanning zero. The blueprint alone lost decisively to both selective opponents. This is evidence of targeted exploitation and substantial room for improvement in equilibrium play.

## Test set

Net bb/100 with two-sided 95% intervals. Each cell uses 100,000 duplicate pairs (200,000 hands). The three variants share deals. “Solve” includes the blueprint. “Full” adds opponent adaptation.

| Opponent | Blueprint | Solve | Full |
|---|---:|---:|---:|
| Random | 634.36 [617.10, 651.63] | 689.78 [672.50, 707.05] | 689.78 [672.50, 707.05] |
| Always-call | 487.58 [470.75, 504.42] | 786.60 [769.41, 803.79] | 1400.98 [1384.21, 1417.75] |
| Always-raise | 405.20 [384.02, 426.37] | 445.18 [423.93, 466.43] | 718.55 [698.63, 738.48] |
| Tight-aggressive | −87.42 [−96.70, −78.14] | −88.90 [−98.36, −79.44] | −7.40 [−14.87, 0.07] |
| Equity | −48.70 [−60.89, −36.51] | −51.47 [−63.80, −39.15] | 143.72 [133.82, 153.62] |

The solver gained 299.02 [281.48, 316.56] against always-call. It showed no clear gain against TAG or equity. The revised model gained 81.50 [72.99, 90.02] against TAG and 195.19 [181.67, 208.71] against equity relative to solving alone. No adjustment triggered against random. See results.csv for paired contrasts. These large gains against scripted policies should not be extrapolated to unfamiliar players.

## Measurement

Each pair uses the same hands and board with the bot switching seats. For each pair, average the bot’s two net bb results and multiply by 100. Report the sample mean plus or minus 1.96 sample standard errors across pairs. Differences are computed within deals before estimating errors. Duplicate dealing reduces card variance. No AIVAT control variate was used. Intervals are marginal and conditional on one trained checkpoint and frozen opponent estimates. They exclude retraining and calibration uncertainty.

The original model lost 100.57 to TAG and 37.59 to equity on development deals. I revised its response to selective aggression and transferred probability away from costly actions first. An intermediate run had an ambiguous JIT cache and was excluded. Final scoring used a fresh cache and new seeds beginning at 60,000,000. Each opponent had a separate 2,000-hand calibration match against solving alone starting at 70,000,000. The model observes hands where the opponent had a decision. Opponent rules were known during development. The test measures new deals against familiar policies.

Random chooses uniformly among legal action types and uniformly among legal raise amounts. Always-raise uses a pot raise or the closest legal size. TAG uses a preflop rank heuristic and postflop Monte Carlo. Equity estimates showdown strength with 32 uniform samples per decision. These opponents do not learn.

## Validation and limitations

1. **Engine.** Four initial tests covered position, betting, settlement and comparison to exhaustive five-card subsets on 2,000 deals. Warm ranking throughput was 15.95 million evaluations/s initially and 14.58 million/s on repeat. Stakes are fixed and fractional chips below 0.5 bb are unsupported.
2. **Baselines.** Three new checks covered reproducibility, hidden cards and perfect duplicate cancellation for always-call self-play. In 10,000 pairs the calling station scored 3.10 [−50.97, 57.16] against random.
3. **Abstraction.** Three tests checked 169 preflop classes, quantiles and action translation. Each postflop feature uses 12 runouts × 8 opposing hands. River uses their mean. Ten clusters per street lose blocker and texture information. The blueprint merges histories using position, street, action count, pot and odds bins. Bet translation is available for discrete labels. Live play retains exact commitments.
4. **Training.** Three tests covered Kuhn and checkpoint policies. External sampling with regret floors and linear averaging reached Kuhn value −0.05569 against −1/18, with exact half-NashConv 0.00130 at 500,000 iterations. Hold’em used five 80,000-iteration epochs across two workers, about 107 seconds total, and reached 7,107 rows. A unilateral response trained for 25,000 iterations scored −12.42 [−41.55, 16.72] at 160,000 and −5.57 [−30.50, 19.35] at 400,000 on 30,000 pairs. A weak response can lose. This probe provides no upper bound on exploitability. Imperfect recall, noisy buckets and worker averaging further limit guarantees.
5. **Solving.** Two checks covered hidden information and an off-tree bet. Fixed evaluation used 24 worlds, six strength samples per world, eight iterations and 45% local policy weight. Opponent strength is weighted heuristically by current odds. The opponent chooses fold or continue against a raise, with remaining cards checked down. The local solver omits re-raises and future betting. Timed mode spends extra work on sampling. A warmed one-second decision took 1.0003 seconds. The ladder measures only fixed work.
6. **Model.** Two tests covered counters and the 0.18 total variation limit relative to the solver. Decisions require 60 opportunities and 99% Wilson bounds for the relevant signals. Repeated monitoring and correlated indicators limit the interpretation of those bounds. There is no formal equilibrium safety guarantee.
7. **Audit.** All 19 tests passed, including two result tests recomputing 25 rows and replaying 150 pairs. Final profiling measured 17.83 µs for a deal plus feature, 7.75 µs for a deal plus 32-sample equity and 0.29 µs for a deal plus ranking. Equity simulation dominates those kernels.

## Priorities

First improve play against selective ranges by retaining prior-street aggression, training with richer public histories and testing multiple training seeds. Next add range-conditioned re-raises and blueprint continuation values to the solver. Cache canonical board features to fund deeper searches. Evaluate on additional unseen opponents and independent calibration pilots before drawing broader conclusions.

