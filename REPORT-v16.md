# FullHouse V16 · Defending against oversized openings

Against the original 10× attacker, **V16 earned +205.22 [+195.73, +214.71] bb/100** on the post-refinement deal stream. V15b earned −13.58 [−19.20, −7.95]. The paired change was **+218.80 [+209.92, +227.68] bb/100**. Brackets give pointwise 95% confidence intervals. All results use the bot’s perspective. Higher is better.

[Interactive comparison](opening-results.html) · [Reproduction instructions](README.md) · [Prior V15b evaluation](REPORT-v15.md)

![V15b and V16 net bb/100 against a range of opening sizes](opening-sizes.svg)

## Diagnosis and change

In the earlier test, a 10× opening meant raising to 21 bb. The oversized portion risked about 20% of the stack available above the blind. Repeated openings at this size could switch off a postflop defense in V15b. The attacker could then raise small leads and fold against larger leads.

Replaying the original 25,000 pairs reproduced the −30.21 bb/100 loss exactly. The attacker folded to about 65% of larger leads and 11% of smaller leads. Over the first 25,000 pairs of the earlier variable-2 check, the corresponding rates were about 36% and 34%. These are averages of session rates. Oversized bets accounted for 12.1% and 13.3% of their respective preflop opening raises. The [public behavior audit](opening-behavior.csv) shows the corresponding rates for the new attackers.

V16 can restore part of the previous defense when the opponent repeatedly raises small bets and folds more often to large bets. It requires observations at both prices, discounts small samples and keeps the earlier exception for selective opponents who frequently re-raise. It uses only public observations. It changes no preflop calling rules. The measured rates can reflect differences in board texture or hand strength as well as a deliberate reaction to price.

In development, the change against the original attacker was +235.60 [+204.90, +266.30] bb/100 on 10,000 pairs. It was +219.28 [+195.30, +243.25] on another 20,000 pairs. This first version was frozen for adversarial training and the initial comparison. [Development](opening-dev.csv) · [Check](opening-check.csv)

## Main comparisons

| Group | V15b | V16 [95% CI] | Paired change [95% CI] |
|---|---:|---:|---:|
| Original 10× opponent | −17.34 | +211.91 [+202.27, +221.55] | +229.25 [+220.05, +238.45] |
| Final 10× check | −13.58 | +205.22 [+195.73, +214.71] | +218.80 [+209.92, +227.68] |
| 10× after refinement | −16.07 | +213.99 [+204.53, +223.44] | +230.06 [+221.02, +239.10] |
| Eight V15b attackers | +2.66 | +70.45 [+67.34, +73.55] | +67.79 [+65.92, +69.66] |
| Eight V16 attackers | +3.61 | +13.21 [+10.15, +16.27] | +9.61 [+8.51, +10.70] |
| Three close matchups repeated | −12.55 | +3.17 [−0.01, +6.36] | +15.73 [+14.11, +17.35] |
| 16 opening sizes | +51.44 | +220.85 [+201.57, +240.14] | +169.41 [+156.88, +181.95] |
| Ten ladder opponents | +461.61 | +461.61 [+457.50, +465.72] | 0.00 [0.00, 0.00] |
| 87 historical opponents | +56.97 | +56.96 [+55.00, +58.93] | 0.00 [−0.01, +0.01] |
| Stack commitment sweep | +114.49 | +114.49 [+103.12, +125.85] | 0.00 [0.00, 0.00] |
| Sizing controls | +538.84 | +538.84 [+515.63, +562.05] | 0.00 [0.00, 0.00] |

The groups give equal weight to each listed opponent. Their composition is artificial. These averages do not estimate expected profit against a human player pool. [Group intervals](opening-summary.csv)

## Original attack and previous gains

| Opponent | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| 10.00 pot | −17.34 | +211.91 [+202.27, +221.55] | +229.25 [+220.05, +238.45] |
| counter-response-4 | +48.08 | +48.08 [+41.19, +54.97] | 0.00 [0.00, 0.00] |
| v7-response-1 | +116.07 | +116.21 [+109.26, +123.16] | +0.14 [−0.12, +0.40] |
| variable-0 | +80.28 | +80.28 [+74.79, +85.77] | −0.01 [−0.02, +0.01] |
| variable-2 | +34.40 | +34.36 [+29.12, +39.60] | −0.03 [−0.10, +0.03] |

Across the 87 historical opponents the largest observed drop was `v8-response-3` at −0.23 [−0.68, +0.22] bb/100. No historical opponent had a paired 95% interval entirely below zero. An interval spanning zero cannot rule out a smaller loss.

[Confirmation](opening-confirm.csv) · [All historical opponents](opening-regression.csv) · [Commitment sweep](opening-sweep.csv) · [Sizing controls](opening-controls.csv)

## Follow-up on the variable-2 regression

The [initial historical run](opening-initial-regression.csv) showed a decline against variable-2 of −0.71 [−1.28, −0.15] bb/100. V16 now asks for more postflop observations and a clearer difference in fold rates when preflop re-raises are often oversized as well. This keeps a few unusual folds from activating the extra pressure against an opponent who makes large bets for value.

The [intermediate comparison](opening-intermediate-regression.csv) recovered the original variable-2 loss. However, the 87-opponent average fell by 0.03 bb/100 and v9-response-4 declined by 0.56 [−1.03, −0.08]. The final version tracks the dispersion of oversized openings. When the opponent uses widely varying amounts, V16 requires more observations and a wider gap in fold rates to distinguish a real pattern from sampling noise.

The historical bank informed both refinements. The revised runs covered all ten ladder opponents, the stack sweep, sizing controls, and all 27 historical opponents from families capable of activating the new rules. The remaining 60 historical opponents and all 16 new search winners could never trigger the refinement. Their stored results carry over exactly because each uses at most one oversized opening amount and their preflop re-raises cannot exceed twice the matched pot. The next table shows a replay of the second stream with the final version. Those deals had already been seen.

| Opponent | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| 10.00 pot | −16.07 | +213.99 [+204.53, +223.44] | +230.06 [+221.02, +239.10] |
| counter-response-4 | +52.85 | +52.85 [+46.66, +59.05] | 0.00 [0.00, 0.00] |
| v7-response-1 | +114.07 | +113.95 [+106.60, +121.31] | −0.12 [−0.34, +0.10] |
| variable-0 | +71.21 | +71.25 [+65.91, +76.59] | +0.04 [−0.05, +0.13] |
| variable-2 | +33.06 | +33.06 [+28.37, +37.76] | 0.00 [−0.01, +0.02] |

[Replayed second stream](opening-review.csv)

### Final check on reserved deals

Both policies faced the three opponents that motivated the changes on another 100,000 duplicate pairs each. The cards were unused. The opponents were known.

| Opponent | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| 10.00 pot | −13.58 | +205.22 [+195.73, +214.71] | +218.80 [+209.92, +227.68] |
| v9-response-4 | +49.27 | +49.28 [+41.93, +56.62] | +0.01 [−0.01, +0.02] |
| variable-2 | +31.57 | +31.57 [+26.54, +36.59] | 0.00 [0.00, 0.00] |

[Final paired intervals](opening-reserve.csv)

## Training against V15b

Eight cross-entropy searches targeted the full fixed-work V15b bot including its opponent-model updates. Each attacker can repeatedly change between bluffing and value, cap postflop bets, target small leads and withhold eligible losing showdowns. The search now spans 2.2× to 49.5× pot, including all-in. The oversize rate is conditional on an eligible opening raise. The multiplier is the requested increment relative to the matched pot before chip rounding. Each opponent uses one such multiplier and a separate ordinary size.

| Opponent | Oversize rate | Pot multiple | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|---:|---:|
| wide-v15b-0 | 6.3% | 16.32× | −31.90 | +192.33 [+183.93, +200.72] | +224.22 [+216.10, +232.35] |
| wide-v15b-1 | 2.4% | 16.43× | −62.81 | +154.85 [+147.55, +162.16] | +217.66 [+210.11, +225.21] |
| wide-v15b-2 | 30.8% | 8.63× | +41.30 | +41.69 [+35.02, +48.36] | +0.39 [−1.27, +2.04] |
| wide-v15b-3 | 13.5% | 24.34× | −15.21 | +67.09 [+59.79, +74.39] | +82.30 [+75.51, +89.09] |
| wide-v15b-4 | 3.5% | 20.46× | +44.72 | +47.73 [+41.53, +53.92] | +3.00 [+1.11, +4.90] |
| wide-v15b-5 | 2.7% | 30.88× | +17.32 | +17.84 [+12.68, +23.01] | +0.52 [−0.86, +1.91] |
| wide-v15b-6 | 10.8% | 15.99× | +5.29 | +15.78 [+9.29, +22.26] | +10.49 [+6.93, +14.06] |
| wide-v15b-7 | 8.5% | 29.94× | +22.54 | +26.26 [+19.75, +32.77] | +3.72 [+1.37, +6.08] |

The strategies informed development. These test cards were held out. [V15b attack results](opening-attacks.csv)

## Searching for responses to V16

Eight additional searches targeted V16 directly. The searches used new candidate draws, selection streams and match streams within the same opponent family. The starting vectors were shared. The lowest V16 win rate was against `wide-v16-1` at −2.95 [−8.77, +2.86] bb/100. Five of eight V16 win-rate intervals were entirely positive. The other three included zero. All eight estimated changes favored V16.

| Opponent | Oversize rate | Pot multiple | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|---:|---:|
| wide-v16-0 | 10.1% | 21.04× | −8.54 | +0.36 [−5.81, +6.54] | +8.91 [+6.23, +11.59] |
| wide-v16-1 | 4.4% | 12.76× | −18.82 | −2.95 [−8.77, +2.86] | +15.87 [+12.60, +19.13] |
| wide-v16-2 | 23.9% | 19.05× | +18.27 | +28.84 [+23.03, +34.66] | +10.57 [+7.69, +13.46] |
| wide-v16-3 | 5.8% | 18.02× | −16.07 | +4.10 [−2.42, +10.62] | +20.17 [+15.26, +25.08] |
| wide-v16-4 | 36.1% | 9.86× | +41.12 | +41.56 [+33.80, +49.32] | +0.44 [−0.28, +1.17] |
| wide-v16-5 | 10.5% | 17.88× | +3.31 | +7.34 [+1.27, +13.41] | +4.02 [+1.62, +6.43] |
| wide-v16-6 | 13.6% | 20.25× | +0.57 | +14.01 [+6.51, +21.51] | +13.44 [+9.47, +17.41] |
| wide-v16-7 | 9.0% | 38.67× | +9.00 | +12.42 [+6.45, +18.38] | +3.42 [+1.64, +5.20] |

[Direct V16 attack results](opening-direct.csv)

### Follow-up on close matches

Three V16 win-rate intervals included zero in the initial test. Those three opponents played on a new stream of 200,000 pairs each with both policies unchanged. This is a post-selection check. The table excludes the original deals. Two intervals moved above zero. The remaining matchup, `wide-v16-1`, had a negative point estimate on both streams. The second interval still includes zero, so a real loss remains possible.

| Opponent | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| wide-v16-0 | −5.33 | +5.22 [+0.85, +9.59] | +10.55 [+8.46, +12.64] |
| wide-v16-1 | −20.01 | −3.16 [−7.45, +1.13] | +16.85 [+14.14, +19.56] |
| wide-v16-3 | −12.32 | +7.46 [+2.35, +12.57] | +19.78 [+16.24, +23.33] |

[Follow-up intervals](opening-repeat.csv)

## Full ladder on new cards

| Opponent | Blueprint | Solve | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|---:|---:|
| random | +592.46 | +505.58 | +885.32 | +885.32 [+862.89, +907.76] | 0.00 [0.00, 0.00] |
| call | +486.86 | +1358.93 | +1795.71 | +1795.71 [+1780.66, +1810.77] | 0.00 [0.00, 0.00] |
| raise | +435.12 | +635.47 | +1096.34 | +1096.34 [+1077.21, +1115.48] | 0.00 [0.00, 0.00] |
| TAG | −105.14 | +8.41 | +54.85 | +54.85 [+49.03, +60.68] | 0.00 [0.00, 0.00] |
| equity | −94.76 | +74.45 | +213.44 | +213.44 [+203.61, +223.26] | 0.00 [0.00, 0.00] |
| tracker | −140.02 | +73.00 | +164.66 | +164.66 [+156.36, +172.96] | 0.00 [0.00, 0.00] |
| bandit | −98.86 | +57.00 | +105.84 | +105.84 [+98.37, +113.32] | 0.00 [0.00, 0.00] |
| blocker | −96.00 | −9.80 | +55.15 | +55.15 [+47.52, +62.79] | 0.00 [0.00, 0.00] |
| switchback | −4.73 | +87.86 | +131.98 | +131.98 [+124.38, +139.59] | 0.00 [0.00, 0.00] |
| near-all-in | −101.78 | −8.25 | +112.81 | +112.81 [+106.33, +119.29] | 0.00 [0.00, 0.00] |

V15b and V16 had identical net returns for every pair in 9 of 10 matchups. This describes only the measured deals. [All ladder intervals](opening-ladder.csv)

## Opening-size stress test

Changing only the requested opening multiplier on a separate stream produced a 10× change of +239.17 [+220.87, +257.47] bb/100. Every V16 interval was positive across the 16 requested sizes. Very large openings also increase the attacker’s exposure. This sweep does not isolate how a different opponent would play that range.

| Opponent | V15b | V16 [95% CI] | Change [95% CI] |
|---|---:|---:|---:|
| 2.25 pot | +204.28 | +204.28 [+180.51, +228.05] | 0.00 [0.00, 0.00] |
| 4.75 pot | +211.96 | +211.96 [+189.06, +234.87] | 0.00 [0.00, 0.00] |
| 5.50 pot | +216.03 | +216.13 [+192.63, +239.62] | +0.10 [−0.32, +0.52] |
| 6.50 pot | +201.92 | +228.24 [+210.95, +245.52] | +26.32 [+14.88, +37.75] |
| 7.50 pot | +106.17 | +222.87 [+205.37, +240.36] | +116.69 [+104.08, +129.30] |
| 9.00 pot | +27.73 | +226.03 [+206.88, +245.19] | +198.31 [+179.40, +217.21] |
| 9.50 pot | −11.47 | +226.53 [+205.87, +247.19] | +238.00 [+219.79, +256.22] |
| 10.00 pot | −9.66 | +229.52 [+208.27, +250.76] | +239.17 [+220.87, +257.47] |
| 10.50 pot | −8.47 | +231.44 [+210.25, +252.64] | +239.91 [+221.37, +258.45] |
| 12.00 pot | −4.76 | +232.65 [+211.25, +254.05] | +237.41 [+219.28, +255.53] |
| 15.00 pot | −3.30 | +231.24 [+210.35, +252.12] | +234.53 [+216.47, +252.59] |
| 20.00 pot | −20.27 | +214.69 [+194.58, +234.80] | +234.96 [+216.80, +253.12] |
| 25.00 pot | −23.45 | +212.42 [+192.10, +232.75] | +235.87 [+217.22, +254.53] |
| 32.00 pot | −19.90 | +217.25 [+196.58, +237.92] | +237.15 [+218.47, +255.83] |
| 40.00 pot | −13.55 | +222.47 [+201.84, +243.10] | +236.02 [+217.21, +254.83] |
| 49.50 pot | −30.23 | +205.96 [+185.82, +226.11] | +236.19 [+217.92, +254.46] |

[Opening sweep](opening-sizes.csv)

## Method and limits

* The final comparison includes **59,400,000 simulated hands** counting all policies. This excludes development, search, candidate validation and test replays. Each primary matchup uses 100,000 duplicate pairs per policy. The three follow-ups use 200,000 pairs each. The sizes, stack sweep and controls use 25,000 pairs per policy. Deals repeat with seats reversed. Opponent updates are delayed until both legs finish.
* Each of the two training rounds starts eight searches with eight generations of 18 candidates. Each candidate plays 500 pairs per generation. Each search selects one of 17 archived vectors on 4,000 validation pairs. Search, validation and evaluation use separate streams. Candidate selection can overstate apparent profits.
* Independent sessions reset every 500 pairs. Intervals use the session mean plus or minus 1.96 standard errors. Changes subtract matched session rates before averaging. Group estimates average opponents within each session. Intervals exclude training uncertainty and have no multiple-comparison adjustment.
* The CFR checkpoint, solver work and action abstraction are unchanged. A time-budgeted deployment can make different decisions. The results test specific responses and cannot establish Nash exploitability. The next experiment should investigate `wide-v16-1`, vary the opening multiplier within each match, test whether the response transfers to previously unseen betting rules and condition the fold estimates on comparable boards and prior betting actions.
