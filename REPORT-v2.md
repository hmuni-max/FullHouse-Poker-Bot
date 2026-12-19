# Range-aware Hold’em bot • second evaluation

The revised bot beat the scripted tight-aggressive opponent at **+53.55 bb/100** [48.47, 58.63]. On the same deals the previous full bot scored −21.75 [−29.19, −14.31]. The paired improvement was **+75.30** [67.41, 83.19]. The earlier −7.40 estimate in [the first report](REPORT-v1.md) came from different deals and calibration data.

## Held-out ladder

All figures are bb/100. Brackets show 95% intervals. Gain is computed from unrounded within-pair differences. The full bot used the original policy against random and always-raise, explaining the exact ties.

| Opponent | Previous | Revised [95% CI] | Paired gain [95% CI] |
|---|---:|---:|---:|
| Random | 698.20 | 698.20 [680.86, 715.53] | 0.00 [0, 0] |
| Always-call | 1412.09 | 1785.72 [1769.42, 1802.02] | 373.62 [354.81, 392.44] |
| Always-raise | 732.23 | 732.23 [712.32, 752.15] | 0.00 [0, 0] |
| Tight-aggressive | −21.75 | 53.55 [48.47, 58.63] | 75.30 [67.41, 83.19] |
| Equity | 134.16 | 230.39 [220.85, 239.94] | 96.23 [83.79, 108.67] |

### What changed against TAG

| Policy | bb/100 [95% CI] | Gain over preceding row |
|---|---:|---:|
| Original blueprint | −99.29 [−108.61, −89.98] | — |
| Range-aware preflop and shallow postflop | 5.69 [−0.51, 11.90] | 104.99 [95.46, 114.51] |
| Deeper solver | 26.23 [19.89, 32.58] | 20.54 [16.62, 24.47] |
| Full model | 53.55 [48.47, 58.63] | 27.32 [20.86, 33.77] |

The largest change came from the combined preflop policy and range-weighted shallow solve. This comparison cannot isolate the effect of history alone. Deeper solving also changes the iteration count and mixing weight. All 45 rows, including the other four ablations, are in [comparison.csv](comparison.csv).

**Position.** The button earned 79.06 [69.62, 88.49] and the big blind earned 28.04 [19.86, 36.23]. Paired gains were 105.07 and 45.53 respectively. Replaying all 100,000 TAG pairs for each full policy reproduced every score. See [position.csv](position.csv).

**Calibration.** Five additional trials used independent 2,000-hand pilots and 10,000 fresh pairs each. The revised bot scored 43.09 to 77.44 bb/100. Each paired improvement interval excluded zero. These checks are separate from the main results. See [sensitivity.csv](sensitivity.csv).

## Implementation

1. The live adapter reconstructs per-street raise counts, last aggressor, checks, calls, relative sizing and price. A 10.14-million-deal table estimates blocked preflop equity by starting class and ten opponent percentile bands. The mean absolute difference from the prior unconditional table was 0.00304. AKo estimated equity changed from 65.86% against an open to 62.70% against a three-bet. Postflop samples use compatible cards and weight actions by strength on the board visible at each street.
2. The new preflop policy mixes a hand-built range and pot-odds strategy with 15% blueprint weight. Postflop the restricted local game initializes regret weights from average blueprint probabilities. It models fold, call, and one representative bet or re-raise. The hero response shares one fold/call strategy across the opponent’s hidden buckets. A blueprint estimate of next-street first-player betting and second-player folding adjusts checkdown values at a reference pot size. This omits raises on that next street, later betting and exact range propagation. Fixed work uses 32 sampled worlds, 12 iterations and a 68% local policy weight.
3. On development data, the narrow range prior cost 332.69 bb/100 against random. Mode 2 now uses the original solver and adjustments when the lower 99% Wilson bound for preflop raising exceeds 25% after at least 60 observations. The gate uses observed actions only. The 0.18 total variation cap applies to the final adjustment within the selected strategy. It does not bound the switch between strategies or distance to equilibrium. The uncapped policy selection is an important limitation.

## Design and verification

The main comparison used five policies × five opponents × 100,000 pairs × two seats, or **5 million scored hands**. Each pair reverses seats on identical cards. Scoring seeds start at 120,000,000. Shared per-opponent statistics were frozen from separate 2,000-hand pilots starting at 130,000,000. Development used seeds starting at 90,000,000 for 20,000 TAG pairs and 4,000 per other opponent. The final ladder used a new JIT cache. Confidence intervals are marginal normal intervals using the sample standard deviation of pair means, conditional on the fixed policies and pilot. Recommendations and gating were developed against these familiar opponent types. New deals do not establish transfer to unseen players.

All 28 tests passed, including hidden-card invariance, off-tree replies, independent interval checks and replay across worker boundaries. On one warmed off-tree flop input, 2,000 fixed-work decisions averaged 135 µs versus 61 µs previously. A one-second decision took 1.001 seconds. Timed mode spends extra work sampling and was not used for scoring.

The original checkpoint, baseline code, card tables and engine were preserved. The deeper solver improves this ladder without establishing lower exploitability. The next priority is learning opponent likelihoods across a broader range of styles and comparing against unseen adaptive opponents. The two exact ties demonstrate why a more robust range model is needed.

