# FullHouse V17 · Changing opening sizes

**Against `wide-v16-1`, V17 earned +50.39 [+42.92, +57.86] bb/100.** V16 earned −3.82 [−9.68, +2.03] on the same 100,000 duplicate pairs. The paired improvement was +54.21 [+47.61, +60.82] bb/100. A second deal stream gave a paired change of +51.08 [+44.30, +57.87] bb/100.

[Interactive comparison](mix-results.html) · [Run instructions](README.md) · [V16 report](REPORT-v16.md)

## Why the matchup changed

The previous report identified a possible loss against this opponent. The old intervals included zero, so the earlier loss was uncertain. The new tests measure changes against the frozen strategy on matched cards.

On the first 20 confirmation sessions against V16, the opponent raised about 24% of small postflop leads, folded to 13% of small leads and folded to 41% of larger leads. That 28 percentage point difference earned little support in V16 because its absolute fold threshold started at 40%. V17 can respond to a large difference even when the larger-bet fold rate is only moderate. It checks that the opponent often raises small leads, rarely folds to them, and has provided enough observations at both prices. Existing safeguards on preflop re-raises remain in place.

The change affects postflop actions. The bot sees only public betting history, its own cards and legitimate showdown information. The opponent’s label and private parameters are unavailable to it. This comparison is observational. Stronger cards, different boards and selection of sizes can also change fold rates.

[Behavior audit](mix-behavior.csv) · [Development deals](mix-dev.csv) · [Second development stream](mix-check.csv)

## Matched results

All values are net bb/100 from the bot’s perspective. Brackets show pointwise 95% confidence intervals. Positive changes favor V17. Each group gives opponents equal weight, so these means describe the test panel and do not predict earnings against a player pool.

| Matchup | V16 | V17 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| wide-v16-2 follow-up | +27.79 | +28.13 [+23.73, +32.52] | +0.34 [−0.30, +0.97] |
| wide-v16-1 | −3.82 | +50.39 [+42.92, +57.86] | +54.21 [+47.61, +60.82] |
| wide-v16-1 on a second stream | +2.44 | +53.52 [+45.43, +61.61] | +51.08 [+44.30, +57.87] |
| Eight V16 attackers | +6.04 | +24.14 [+21.30, +26.98] | +18.09 [+16.55, +19.64] |
| Eight V16 attackers on a second stream | +6.42 | +23.07 [+19.98, +26.16] | +16.66 [+15.24, +18.07] |
| Eight V17 attackers | +8.26 | +12.71 [+9.76, +15.66] | +4.45 [+3.53, +5.36] |
| All 16 previous opening attackers | +42.16 | +51.07 [+48.47, +53.68] | +8.91 [+8.10, +9.72] |
| 87 older adversaries | +59.15 | +59.15 [+57.19, +61.12] | 0.00 [0.00, +0.01] |
| All 103 earlier adversaries | +56.51 | +57.90 [+56.19, +59.60] | +1.39 [+1.26, +1.51] |
| Ten ladder opponents | +459.74 | +459.74 [+455.30, +464.18] | 0.00 [0.00, 0.00] |
| 16 fixed size checks | +216.94 | +218.37 [+203.21, +233.53] | +1.43 [−1.18, +4.03] |
| Stack commitments | +115.96 | +115.96 [+103.93, +128.00] | 0.00 [0.00, 0.00] |
| Sizing controls | +551.84 | +551.84 [+525.45, +578.23] | 0.00 [0.00, 0.00] |

The 102 earlier opponents excluding the original target had an average paired change of +0.81 [+0.71, +0.92] bb/100. Their lowest estimated change was `wide-v16-2` at −1.87 [−3.53, −0.21]. The following earlier opponents had a 95% interval entirely below zero for the change. `wide-v16-2` −1.87 [−3.53, −0.21]. An interval that includes zero cannot establish identical performance.

[Summary](mix-summary.csv) · [Earlier opening searches](mix-prior.csv) · [87 historical opponents](mix-history.csv)

## Follow-up on wide-v16-2

The first 100,000 pairs showed a change of −1.87 [−3.53, −0.21] bb/100 against wide-v16-2. That result was selected from many comparisons. The following table uses 200,000 additional pairs, with unchanged policies. It excludes the original selection deals. The decline did not repeat. An interval spanning zero leaves room for a small loss or gain.

| Opponent | V16 | V17 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|
| wide-v16-2 | +27.79 | +28.13 [+23.73, +32.52] | +0.34 [−0.30, +0.97] |

[Follow-up scores](mix-holdout.csv)

## Prior safeguards

| Opponent | V16 | V17 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|
| wide-v16-1 | −3.82 | +50.39 [+42.92, +57.86] | +54.21 [+47.61, +60.82] |
| 10.00 pot | +207.71 | +207.61 [+198.23, +217.00] | −0.09 [−0.61, +0.42] |
| counter-response-4 | +46.11 | +46.11 [+40.39, +51.82] | 0.00 [0.00, 0.00] |
| v9-response-4 | +44.22 | +44.22 [+36.28, +52.16] | 0.00 [0.00, 0.00] |
| v7-response-1 | +110.34 | +110.34 [+102.87, +117.81] | 0.00 [0.00, 0.00] |
| variable-0 | +68.13 | +68.13 [+62.84, +73.41] | 0.00 [0.00, 0.00] |
| variable-2 | +32.25 | +32.25 [+26.46, +38.03] | 0.00 [0.00, 0.00] |

[All confidence intervals](mix-confirm.csv)

## Attacks trained on V16

The attacker chooses between two prices, changes their probability according to its own cards and current bluff or value phase, then adds random variation. Prices are requested multiples of the matched pot above the current high bet. They are rounded to chips and capped by the effective stack. The oversize chance is conditional on an eligible opening raise. In 320 of 320 audited sessions across both search rounds, the attacker actually made oversized openings at more than one price.

| Opponent | Oversize chance | Prices before jitter | V16 | V17 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|---:|---:|
| mix-v16-0 | 4.2% | 11.21× / 20.05× | −10.05 | +44.83 [+37.05, +52.62] | +54.89 [+47.97, +61.80] |
| mix-v16-1 | 12.7% | 19.83× / 10.07× | +2.77 | +48.14 [+41.01, +55.28] | +45.37 [+39.12, +51.62] |
| mix-v16-2 | 5.8% | 18.02× / 6.00× | −6.86 | −5.55 [−11.72, +0.62] | +1.32 [−0.78, +3.41] |
| mix-v16-3 | 5.1% | 18.30× / 32.15× | −10.28 | −4.01 [−11.14, +3.12] | +6.27 [+3.01, +9.53] |
| mix-v16-4 | 9.9% | 35.20× / 19.72× | +9.12 | +9.24 [+3.40, +15.09] | +0.13 [−0.05, +0.31] |
| mix-v16-5 | 41.4% | 8.26× / 27.92× | +48.47 | +49.64 [+40.92, +58.36] | +1.17 [−0.91, +3.24] |
| mix-v16-6 | 19.6% | 19.68× / 23.64× | +6.05 | +20.78 [+14.65, +26.91] | +14.73 [+10.63, +18.83] |
| mix-v16-7 | 7.2% | 38.55× / 22.38× | +9.13 | +30.02 [+21.65, +38.38] | +20.88 [+15.36, +26.40] |

The separate repeat found two losses with intervals below zero against V17. They were `mix-v16-2` −12.00 [−19.01, −4.98], `mix-v16-3` −8.42 [−16.17, −0.68] bb/100. Both point estimates improved relative to V16, although the paired interval against mix-v16-2 included zero. These opponents raised frequently against small leads while also folding to them more often than the original target.

[First evaluation](mix-attacks.csv) · [Repeat on new deals](mix-replication.csv)

## Direct attacks on frozen V17

A separate search used new training, validation and match deals within the same strategy family. Its results were held out from policy design. Two opponents had intervals entirely below zero against V17. Those losses were `mix-v17-0` −8.53 [−14.24, −2.82], `mix-v17-2` −7.70 [−13.90, −1.51] bb/100. The bot improved relative to V16 in both matchups. Both attackers folded to small leads more often than wide-v16-1 did, reducing the new response. The next experiment should separate bluffs and value raises in these situations and evaluate any change on a new attacker family.

| Opponent | Oversize chance | Prices before jitter | V16 | V17 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|---:|---:|
| mix-v17-0 | 8.1% | 20.11× / 29.12× | −12.25 | −8.53 [−14.24, −2.82] | +3.73 [+1.60, +5.85] |
| mix-v17-1 | 7.9% | 22.17× / 10.16× | −3.47 | +19.11 [+12.66, +25.56] | +22.58 [+18.43, +26.72] |
| mix-v17-2 | 5.8% | 18.02× / 6.00× | −8.64 | −7.70 [−13.90, −1.51] | +0.94 [−0.95, +2.82] |
| mix-v17-3 | 11.3% | 18.25× / 33.79× | +3.56 | +5.33 [−1.48, +12.13] | +1.77 [+0.35, +3.18] |
| mix-v17-4 | 7.0% | 20.07× / 9.03× | +28.02 | +28.12 [+22.58, +33.66] | +0.10 [−0.21, +0.40] |
| mix-v17-5 | 38.0% | 8.40× / 30.68× | +15.05 | +16.82 [+8.80, +24.84] | +1.77 [−0.90, +4.44] |
| mix-v17-6 | 30.2% | 10.11× / 18.03× | +28.82 | +30.38 [+23.75, +37.00] | +1.55 [−0.45, +3.55] |
| mix-v17-7 | 8.7% | 40.99× / 10.81× | +14.98 | +18.14 [+11.30, +24.99] | +3.16 [+0.37, +5.95] |

[Direct attack scores](mix-direct.csv)

## Full ladder

| Opponent | Blueprint | Solve | V16 | V17 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|---:|---:|
| random | +595.97 | +512.42 | +895.20 | +895.20 [+870.47, +919.92] | 0.00 [0.00, 0.00] |
| call | +505.57 | +1354.12 | +1803.11 | +1803.11 [+1788.24, +1817.99] | 0.00 [0.00, 0.00] |
| raise | +409.22 | +612.26 | +1081.90 | +1081.90 [+1062.24, +1101.57] | 0.00 [0.00, 0.00] |
| TAG | −118.84 | +4.54 | +44.50 | +44.50 [+39.13, +49.88] | 0.00 [0.00, 0.00] |
| equity | −109.94 | +66.94 | +194.64 | +194.64 [+184.33, +204.95] | 0.00 [0.00, 0.00] |
| tracker | −145.32 | +85.28 | +167.23 | +167.23 [+159.69, +174.78] | 0.00 [0.00, 0.00] |
| bandit | −100.72 | +51.45 | +104.69 | +104.69 [+97.61, +111.76] | 0.00 [0.00, 0.00] |
| blocker | −88.01 | −3.23 | +54.48 | +54.48 [+47.66, +61.30] | 0.00 [0.00, 0.00] |
| switchback | −1.68 | +106.22 | +134.24 | +134.24 [+126.25, +142.23] | 0.00 [0.00, 0.00] |
| near-all-in | −102.36 | −4.71 | +117.39 | +117.39 [+110.02, +124.76] | 0.00 [0.00, 0.00] |

V16 and V17 produced identical net scores for every pair in 10 of 10 matchups. This comparison holds for these cards and fixed-work settings. [All ladder intervals](mix-ladder.csv)

## Sensitivity to opening size

![Win rates at 16 opening sizes](mix-sizes.svg)

This sweep changes a single fixed size on the earlier 10× attacker. The mixed-size attacks above test how the bot responds when prices change within a match. [Fixed price sweep](mix-sizes.csv) · [Stack commitments](mix-sweep.csv) · [Sizing controls](mix-controls.csv)

## Method and limits

* The final panels cover **65,400,000 simulated hands** including the reference policies. Training, selection, diagnostics, development and test replays are excluded. Each primary matchup used 100,000 duplicate pairs per policy. The follow-up used 200,000 pairs per policy. The three sensitivity panels used 25,000 each. The same cards were played in both seats. Both model updates were applied after a pair finished.
* The two search rounds each ran eight cross-entropy searches. Each search evaluated 18 candidates for eight generations over 500 pairs per candidate, then chose the best of 17 archived vectors over 4,000 other pairs. Both rounds used the same starting points. The first round informed development. The second targeted the frozen V17 policy, including its live model updates. Development and check streams used 10,000 and 20,000 pairs per opponent.
* Models reset after 500 duplicate pairs. Intervals use the standard error across independent sessions multiplied by 1.96. Paired changes use unrounded session differences. Group averages combine opponents within sessions before estimating uncertainty. The intervals exclude training uncertainty and have no multiple-comparison correction.
* These are empirical searches for exploits. They cannot bound Nash exploitability. The blueprint, action abstraction and solver work budget are unchanged. A deployment using the wall-clock budget can choose different actions. Long sessions and opponents that change their own strategy in response to the defense need further testing.
