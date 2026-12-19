# V6 · Defending against large bets that leave chips behind

**V6 won 113.99 bb/100 against the 95% value bettor.** V5 lost 12.14 on the same fresh deals. The estimated improvement was 126.14 bb/100 [119.72, 132.56]. The strongest new adversary still poses a challenge, and V6 earns less against random and always-raise opponents.

## What changed

V5 treated a literal all-in as a special case. V6 uses the actual bet and remaining stack even when the opponent leaves a single chip. It learns how often the opponent commits at least a given fraction of the effective stack for each street and raise context. It smooths observations across nearby sizes and interpolates between 21 points. The resulting continuous estimate helps set the opponent's range. Smaller bets still use the existing solver's size bins and discrete actions.

The response weight grows smoothly with the price, amount at risk and fraction committed. V6 compares preflop range equity with the price of calling and uses a heuristic postflop equity threshold. It can re-raise for value when legal. The blend can give this response up to 94% of the action probability. That exceeds the earlier exploit adjustment's 18% cap. Both versions use history.npz.

## Full ladder on fresh deals

Numbers are net bb/100 for the bot. Gain is V6 minus V5. Every row uses 100,000 seat-swapped duplicate pairs per policy. Blueprint and solve provide controls for the full policies. The [ladder CSV](commit-ladder.csv) includes every interval.

| Opponent | Blueprint | Solve | V5 | V6 [95% CI] | Paired gain [95% CI] |
|---|---:|---:|---:|---:|---:|
| Random | 612.97 | 514.34 | 731.59 | 375.62 [364.77, 386.46] | −355.97 [−369.22, −342.73] |
| Always-call | 497.39 | 1345.97 | 1792.73 | 1792.73 [1774.62, 1810.83] | 0.00 [0.00, 0.00] |
| Always-raise | 421.84 | 627.34 | 1046.43 | 1007.93 [988.05, 1027.82] | −38.49 [−49.91, −27.07] |
| TAG | −106.97 | 7.12 | 45.88 | 47.84 [42.37, 53.30] | 1.95 [−0.51, 4.42] |
| Equity | −100.77 | 77.35 | 205.12 | 210.88 [201.35, 220.41] | 5.76 [−0.79, 12.31] |
| Tracker | −141.56 | 70.94 | 164.43 | 159.57 [151.92, 167.21] | −4.86 [−9.05, −0.68] |
| Adaptive bandit | −99.20 | 50.74 | 111.78 | 113.47 [106.13, 120.82] | 1.70 [−6.15, 9.54] |
| Blocker | −92.74 | −7.25 | 27.29 | 35.03 [27.13, 42.93] | 7.74 [4.10, 11.38] |
| Switchback | −19.40 | 87.98 | 140.10 | 140.65 [132.68, 148.62] | 0.55 [−0.92, 2.02] |
| Near-all-in (95%) | −97.71 | 4.45 | −12.14 | 113.99 [106.74, 121.25] | 126.14 [119.72, 132.56] |

The TAG interval for the paired difference includes zero. V6 earned 355.97 fewer bb/100 against random and 38.49 fewer against always-raise. The model assumes larger, rarer bets imply stronger hands. This is a poor fit for a bettor whose sizing is independent of hand strength.

## Varying only the value-bet size

The [controlled sweep](commit-sweep.csv) used 25,000 duplicate pairs per size. The opponent's hand-strength thresholds stayed fixed. Each percentage refers to the fraction of chips above the previous commitment that it bets for value, subject to chip rounding and legal raise limits.

![V5 and V6 results at seven sizes with 95% intervals](commit-sweep.svg)

| Opponent | V5 | V6 [95% CI] | Paired gain [95% CI] |
|---|---:|---:|---:|
| 35.0% | −70.28 | 32.05 [15.09, 49.00] | 102.33 [85.89, 118.77] |
| 55.0% | −2.93 | 107.31 [93.48, 121.14] | 110.24 [94.86, 125.62] |
| 75.0% | −8.63 | 108.37 [94.19, 122.55] | 117.00 [101.44, 132.55] |
| 90.0% | −13.97 | 107.74 [93.13, 122.36] | 121.72 [105.77, 137.66] |
| 98.0% | −16.84 | 107.12 [92.30, 121.94] | 123.96 [107.51, 140.42] |
| 99.5% | −18.17 | 106.77 [92.05, 121.48] | 124.94 [108.77, 141.10] |
| 100.0% | 110.26 | 110.07 [95.50, 124.64] | −0.19 [−1.61, 1.23] |

Moving from 99.5% to 100% produced a paired difference of +3.31 bb/100 [−4.34, 10.95] for V6 and +128.43 [111.48, 145.38] for V5. The measured gap shrank by 125.13 [109.08, 141.18]. These differences use unrounded session scores on the same deals, separate from the main ladder.

## Adversaries trained against V6

I froze V6 after a 10,000-pair development test against the 95% opponent. On that pilot V5 scored −8.72 and V6 +121.91. Three independent cross-entropy searches then optimized 23 parameters against the full updating V6 policy. Seven new parameters control preflop and postflop value sizes, strength and time effects, random variation, bluff size and bluff frequency. Each search used six generations, sixteen policies per generation and four elites. Training covered 288,000 hands. Validation covered 234,000 more across 13 archived candidates per search.

Each search winner played both full bots on 100,000 fresh pairs. The [attack matrix](commit-attacks.csv) also includes six previously trained adversaries. Only the first three were trained against V6. The suffixes identify replicates.

| Opponent | V5 | V6 [95% CI] | Paired gain [95% CI] |
|---|---:|---:|---:|
| variable-0 | −10.57 | −4.67 [−10.46, 1.12] | 5.90 [1.53, 10.27] |
| variable-1 | 36.75 | 7.76 [0.78, 14.74] | −28.99 [−34.91, −23.07] |
| variable-2 | −45.78 | 14.27 [8.72, 19.81] | 60.05 [53.71, 66.39] |
| trained-4-0 | 32.09 | 23.09 [17.86, 28.32] | −9.00 [−13.48, −4.52] |
| trained-4-1 | 44.93 | 44.52 [38.83, 50.20] | −0.41 [−2.64, 1.82] |
| trained-4-2 | 55.43 | 52.89 [46.58, 59.20] | −2.54 [−4.24, −0.85] |
| trained-5-0 | 0.50 | 2.14 [−3.19, 7.47] | 1.65 [−1.09, 4.39] |
| trained-5-1 | 9.51 | 12.52 [6.56, 18.48] | 3.01 [−0.75, 6.77] |
| trained-5-2 | 49.16 | 48.30 [41.29, 55.30] | −0.87 [−2.50, 0.77] |

The highest validation return belonged to variable-0. Its first test was inconclusive. I ran a [second test](commit-replication.csv) on a fresh 200,000 pairs. V6 scored −2.03 [−6.14, 2.08] against it, a paired gain of 9.69 [6.54, 12.83] over V5. Both V6 estimates include zero. Variable-1 also exposed a tradeoff, with a drop of 28.99 bb/100 relative to V5. These searches examine a restricted policy family. Exact exploitability is unknown.

## Measurement and verification

The ladder covered 8 million hands, the nine trained opponents 3.6 million, the size sweep 700,000 and the replication 800,000. Each session starts with empty statistics. Each pair replays both seats with identical cards before the bots receive updates. The 95% intervals use 1.96 standard errors across independent 500-pair session means, computing paired differences first. These are pointwise intervals conditional on the selected policies. Opponents within the trained panel share test cards.

All 64 tests passed. The result checks recalculate every reported ladder, attack, sweep and replication interval, and replay one full session per matchup and policy. The full solver used 32 sampled worlds and 12 local iterations with fixed work. The timed API uses extra sampling and was checked separately for legal play. I replayed one 1,000-hand session per new adversary through the public observation interface. All scores and model counters matched the compiled loop within numerical precision. The three agents used 62, 98 and 103 distinct raise fractions respectively when at least 25 bb were available above the current commitment.

Seed ranges start at 1,000,000,000 for development, 1,010,000,000 for training, 1,020,000,000 for validation, 1,030,000,000 for the ladder, 1,040,000,000 for attacks, 1,050,000,000 for the sweep and 1,060,000,000 for replication. The [README](README.md) includes commands and array layouts. See the [V5 report](REPORT-v5.md) for the original weakness.

The next experiment should measure how strongly size predicts hand strength before tightening the response to large bets. A held-out test against both random sizing and mixed value/bluff strategies would show whether that recovers the lost profit.
