# EXHAUSTIVE WEAKNESS REPORT — Current Poker Bot (commit ddf11c1)

**Bot:** Improved FullHouse Poker Bot (branch `safety-improvements`, commit `ddf11c1`)
**Testing Date:** 2026-12-28
**Configuration:** safety_floor=0.15, exploit_cap=0.30, aggression_boost=0.03-0.06 (strength-scaled)

---

## EXECUTIVE SUMMARY

The current bot is decisively better than V17 against non-passive opponents (+119.60 to +287.33 bb/100 vs V17's +3.65 vs k=3). However, **significant weaknesses remain**, particularly:

1. **Extreme bb/100 variance vs thinking opponents** (-138.67 to +287.33 vs k=3 on equal-size samples)
2. **Poor showdown performance vs equity-aware opponents** (39.8-41.7% showdown win rate vs k=3/k=4)
3. **Position disadvantage vs tight opponents** (seat 1 OOP struggles significantly)
4. **Over-committing in big pots despite SPR controls**

---

## PART 1: HEAD-TO-HEAD vs V17 (SAME SEED, SAME OPPONENT)

| Condition | Original V17 | Current Bot | Improvement |
|-----------|-------------|-------------|-------------|
| k=3, 1000 deals, seed 0 | +3.65 bb/100 | +119.60 bb/100 | ~33x |
| Win rate (1000 deals) | 62.80% | 63.40% | +0.60% |
| k=3, 300 deals, seed 0 | +139.00 bb/100 | +287.33 bb/100 | ~2.1x |
| Win rate (300 deals) | 66.33% | 68.33% | +2.00% |

**Verdict:** Current bot is strictly better than V17 on bb/100 (the metric that matters most), with equivalent win rates.

---

## PART 2: COMPREHENSIVE OPPONENT COMPARISON (500 deals, seed 0)

| Opponent | Type | bb/100 | Win Rate | Showdown WR (seat 0) | Assessment |
|----------|------|--------|----------|---------------------|------------|
| k=0 | Random | **+658.70** | 35.80% | 45.1% | Crushed |
| k=1 | Passive check/call | **+2389.30** | 64.20% | 47.8% | Dominated |
| k=2 | Always bet | **+1092.60** | 27.00% | 52.8% | Trapped |
| k=3 | Equity-based bettor | **+117.40** | 66.20% | **41.7%** | **Toughest** |
| k=4 | Conservative equity | **+176.60** | 44.60% | **39.8%** | **2nd toughest** |

### Street-by-Street BB per Hand-Street (seed 0)

| Opponent | Preflop | Flop | Turn | River | Pattern |
|----------|---------|------|------|-------|---------|
| k=0 Random | +18.57 | +27.42 | +27.04 | +22.55 | Profitable all streets |
| k=1 Passive | +1.97 | +6.92 | +8.10 | +7.10 | Profitable, increases postflop |
| k=2 Always bet | +9.05 | +21.73 | +33.47 | +42.73 | Profitable, increases postflop (trapping) |
| k=3 Equity bettor | +2.57 | +9.90 | +9.97 | +12.77 | **Modest profits, all streets** |
| k=4 Conservative | +3.06 | +10.94 | +11.48 | +10.66 | **Modest profits, all streets** |

**Pattern:** Against thinking opponents (k=3, k=4), per-street profits are modest (+2.57 to +12.77 bb/hand-street). Against non-thinking opponents, profits are much higher. The bot exploits predictable opponents well but struggles against adaptive ones.

---

## PART 3: VARIANCE ANALYSIS vs k=3 (300 deals, multiple seeds)

| Seed Offset | bb/100 | Win Rate | Assessment |
|-------------|--------|----------|------------|
| 0 | +287.33 | 68.33% | Strong |
| 100 | +77.17 | 64.00% | Moderate |
| 300 | **-138.67** | 60.33% | **Losing despite winning 60% of hands** |
| 500 | +98.00 | 62.33% | Moderate |
| 1000 deals, seed 0 | +119.60 | 63.40% | Moderate |
| 1000 deals, seed 1000 | +160.70 | 61.60% | Moderate |

### Variance Interpretation (CRITICAL WEAKNESS)

The win rate is remarkably stable (60-68%) across all seed ranges, but bb/100 swings from **-138.67 to +287.33** — a **426 bb/100 range**. This means:

- The bot wins a consistent percentage of hands (~62-68%)
- But the **size of pots won vs lost** varies dramatically by deal range
- When the bot loses, it loses **much bigger pots** than when it wins
- Winning 60% of hands but losing money (-138.67 bb/100) indicates **catastrophic pot-size mismanagement**

**Root cause:** The bot over-commits chips in specific losing runouts. The SPR commitment control (commits >25% of stack requires equity >= 80% of commit fraction) helps but is insufficient. The pot-odds folding only applies to bets > pot size, so medium-sized bets with weak equity still get called too often.

---

## PART 4: POSITION ANALYSIS

From earlier testing (seed 0, k=3/k=4):

| Opponent | Seat 0 (IP) | Seat 1 (OOP) | Seat 1 vs Seat 0 |
|----------|-------------|--------------|------------------|
| k=3 Equity bettor | +555.00 bb | +8.00 bb | **1.4%** |
| k=4 Conservative equity | +454.50 bb | **-274.50 bb** | **-60%** |

**CRITICAL WEAKNESS:** Against thinking opponents, nearly **all profit comes from being in position**. Seat 1 vs k=4 actually **loses money** (-274.50 bb) while seat 0 wins (+454.50 bb). The position adjustment in the current code (tighten calling OOP, reduce c-bet OOP) helps but is insufficient.

### Why OOP struggles:
1. **No preflop position adjustment** — Preflop OOP (seat 1 facing a raise) gets no tightening treatment. Only postflop (`street > 0`) gets position adjustments.
2. **C-bet reduction is only 12%** — May be too small against tight OOP opponents who don't fold to c-bets.
3. **OOP calling threshold may be too loose** — The fold pressure formula (`min(0.25, bet_to_pot * 0.15)`) only shifts up to 25% of mass to fold, which may not be enough against value-heavy opponents.

---

## PART 5: SHOWDOWN ANALYSIS (CRITICAL WEAKNESS)

Against thinking opponents, the bot loses more showdowns than it wins:

| Opponent | Showdowns | Seat 0 Wins | Seat 0 WR | Seat 1 Wins | Seat 1 WR |
|----------|-----------|-------------|-----------|-------------|-----------|
| k=3 | 60 | 25 | **41.7%** | 32 | 53.3% |
| k=4 | 319 | 127 | **39.8%** | 170 | 53.3% |
| k=0 | 82 | 37 | **45.1%** | 42 | 51.2% |
| k=2 | 233 | 123 | **52.8%** | 102 | 43.8% |

**Pattern:** Seat 0 (bot) wins **fewer than 42% of showdowns** vs k=3 and k=4. Seat 1 (opponent as seat 0 when bot is seat 1) wins **53.3%** of showdowns vs both k=3 and k=4.

**This means:** The bot is either:
1. Getting to showdown with too weak hands (not folding enough when beaten)
2. Not folding to river bets with medium-strength hands
3. Not value-betting thinly enough when ahead
4. Getting bluffed off good hands too often

---

## PART 6: CODE-LEVEL WEAKNESSES

### W1: Dead Code — `spr` variable computed but never used (line 611)
```python
spr = remaining_stack / pot_size if pot_size > 0 else 99.0
```
The SPR value is calculated but never referenced in any decision. The SPR commitment control uses `commit_fraction` instead, which is related but not the same concept. This is dead code that should either be used or removed.

### W2: No Preflop Position Adjustment (lines 576-603)
```python
if street > 0:  # postflop
    if bot_seat == 1:  # out of position postflop
        ...
else:  # in position postflop (seat 0): can be more aggressive
    pass
```
Preflop OOP gets **zero** position adjustment. Seat 1 facing a preflop raise uses the same strategy as seat 0. This is a major leak against aggressive preflop opponents.

### W3: Pot-Odds Folding Only for Bets > Pot Size (lines 539-556)
```python
if bet_to_pot > 1.0:
    # Only apply pot-odds folding when facing a large bet
```
Small/medium bets (0.33-1.0x pot) don't get pot-odds analysis. Against opponents who bet small with strong hands (value betting thin), the bot calls too much with weak equity. This is exploitable.

### W4: No Calling-Station Detection
The bot has no logic to detect opponents who never fold. Against calling stations:
- The aggression boost still fires (shifting fold→bet mass)
- Bluffs fail repeatedly but continue
- Value betting should be increased but isn't

### W5: No 3-Bet Frequency Adjustment
Against opponents who 3-bet frequently preflop:
- The bot doesn't tighten its opening range
- It doesn't 4-bet bluff or 4-bet for value more
- It doesn't fold more to 3-bets with marginal hands

### W6: No C-Bet Frequency Adjustment
Against opponents who c-bet frequently:
- The bot doesn't float (call with intention to bluff later streets) more
- It doesn't fold less to c-bets with backdoor draws
- It doesn't raise c-bets more as a bluff

### W7: Aggression Boost on Very Weak Hands (lines 657-669)
```python
strength_factor = b / 9.0  # bucket 0-9, 0=weak, 9=strong
aggression = 0.03 * (0.2 + 0.8 * strength_factor)  # 0.6% to 3%
```
Even bucket 0 (weakest) hands get a 0.6% aggression boost. Against tight opponents who don't fold to light aggression, this spews chips. Against calling stations, this is particularly bad.

### W8: Safety Floor and Exploit Cap Hardcoded (lines 21-22, 77-84)
```python
SAFETY_FLOOR = 0.15  # hardcoded, not from config.json
EXPLOIT_CAP = 0.30   # hardcoded, not from config.json
```
These values were originally in config.json but are now hardcoded in source. If config.json is changed, the bot doesn't reflect it. This makes tuning and A/B testing harder.

### W9: Opponent Aggression Adjustment Needs 10+ Observations (line 634)
```python
if self.opp_bet_facing > 10:
```
Against new opponents or in short sessions (< 10 betting rounds), the aggression adjustment never activates. This means the bot plays the same vs tight and aggressive opponents until it has enough data.

### W10: No Board Texture Consideration
The bot doesn't adjust for:
- Wet vs dry boards (draw-heavy vs draw-light)
- Paired boards (full house possibilities)
- Monotone boards (flush possibilities)
- Connected boards (straight possibilities)

This means the bot plays the same on K♣7♠2♦ (dry) as on J♦T♦9♣ (wet), which is suboptimal.

### W11: No Stack-to-Pot Ratio Preflop Analysis
SPR commitment control only applies postflop (`street > 0`). Preflop all-in decisions don't get SPR analysis, so the bot can over-commit preflop with medium hands.

### W12: Muck-Rate Adjustment May Be Miscalibrated (lines 502-517)
The muck-rate adjustment shifts fold→bet mass when opponents muck frequently. But:
- It only applies when `cost_m == 0` (not facing a bet) — correct
- The shift is `0.15 * muck_rate`, which could be up to 15% of fold mass
- Against opponents who muck strong hands (selective showdown), this adjustment is backwards — it should shift toward checking/folding, not betting

---

## PART 7: STREET-BY-STREET WEAKNESS ANALYSIS

### Preflop (street 0)
- **No position adjustment** for OOP (seat 1)
- **No 3-bet frequency exploitation**
- **No SPR analysis** for all-in decisions
- Profitable vs all opponents (+1.97 to +18.57 bb/hand-street)

### Flop (street 1)
- **No board texture adjustment** (wet/dry, paired, monotone, connected)
- **C-bet reduction only 12% OOP** — may be insufficient
- **No c-bet frequency exploitation** (float/raise vs frequent c-bettors)
- Modest profits vs thinking opponents (+6.92 to +10.94 bb/hand-street)

### Turn (street 2)
- **SPR commitment control active** but threshold (>25% stack) may be too loose
- **Pot-odds folding only for bets > pot** — medium bets not analyzed
- **Opponent aggression adjustment active** but needs 10+ observations
- Similar profits to flop vs thinking opponents (+8.10 to +11.48 bb/hand-street)

### River (street 3)
- **No showdown value assessment** — doesn't explicitly check if hand has showdown value before betting
- **No polarized vs linear betting adjustment** — doesn't adjust bet sizing based on hand strength distribution
- **Showdown win rate vs k=3/k=4 is 39.8-41.7%** — losing most showdowns
- Modest profits vs thinking opponents (+7.10 to +12.77 bb/hand-street)

---

## PART 8: PRIORITIZED WEAKNESS REMEDIATION PLAN

### P0 — Critical (fix immediately)

**W1: Showdown performance vs thinking opponents**
- Add explicit showdown value assessment on river: check if hand has showdown value before betting/calling
- Add reverse implied odds consideration: don't call large bets with dominated hands
- Add better fold-to-river-bet logic when equity is below pot odds

**W2: Preflop position adjustment**
- Add tightening for seat 1 facing preflop raises (similar to postflop OOP logic)
- Add 3-bet frequency adjustment: tighten opening vs frequent 3-bettors
- Add SPR analysis preflop for all-in decisions

**W3: Reduce bb/100 variance**
- Analyze losing hands where bot wins hand% but loses bb — identify specific runout patterns
- Add post-flop commitment threshold: don't commit stack with <X% equity vs opponent's range
- Tighten SPR commitment control (lower threshold from 25% to 15%, require higher equity)

### P1 — High

**W4: Pot-odds folding for all bet sizes**
- Remove the `bet_to_pot > 1.0` restriction — apply pot-odds folding to all bet sizes
- Adjust fold pressure based on bet size (smaller bets = less fold pressure, larger bets = more)

**W5: Calling-station detection**
- Track opponent fold-to-bet rate
- Against calling stations (low fold rate), reduce bluffing, increase value betting
- Against folders (high fold rate), increase bluffing

**W6: Board texture adjustment**
- Add wet/dry board detection
- Adjust continuation betting and calling based on board texture
- On wet boards, bet more for protection; on dry boards, bet less

### P2 — Medium

**W7: Aggression boost calibration**
- Reduce aggression to 0% for bucket 0-2 (weakest hands)
- Only apply aggression boost for bucket 5+ (medium+ strength)

**W8: Config-driven guardrails**
- Read safety_floor and exploit_cap from config.json instead of hardcoding
- Allow tuning without code changes

**W9: Remove dead code**
- Remove unused `spr` variable or use it in decision logic

**W10: Opponent aggression adjustment threshold**
- Reduce from 10 observations to 5 for earlier activation
- Add minimum sample size confidence interval before adjusting

---

## PART 9: RAW TEST DATA

### Full matchup table (500 deals, seed 0):

```
k=0 (random)                bb/100: +658.70  win: 35.80%  (179W/260L/61T)
k=1 (passive check/call)    bb/100: +2389.30 win: 64.20%  (321W/110L/69T)
k=2 (always bet)            bb/100: +1092.60 win: 27.00%  (135W/336L/29T)
k=3 (equity bettor)         bb/100: +117.40  win: 66.20%  (331W/82L/87T)
k=4 (conservative equity)   bb/100: +176.60  win: 44.60%  (223W/183L/94T)
```

### Variance vs k=3 (300 deals each):

```
seed 0:   bb/100 +287.33, win 68.33%
seed 100: bb/100 +77.17,  win 64.00%
seed 300: bb/100 -138.67, win 60.33%  ← LOSING despite 60% win rate
seed 500: bb/100 +98.00,  win 62.33%
seed 0, 1000 deals: bb/100 +119.60, win 63.40%
seed 1000, 1000 deals: bb/100 +160.70, win 61.60%
```

### Position breakdown (seed 0):

| Opponent | Seat 0 (IP) | Seat 1 (OOP) |
|----------|-------------|--------------|
| k=3 Equity bettor | +555.00 bb | +8.00 bb |
| k=4 Conservative equity | +454.50 bb | -274.50 bb |

### Showdown stats (seat 0 perspective):

| Opponent | Total | Seat 0 Wins | Seat 0 WR |
|----------|-------|-------------|-----------|
| k=3 | 60 | 25 | 41.7% |
| k=4 | 319 | 127 | 39.8% |
| k=0 | 82 | 37 | 45.1% |
| k=2 | 233 | 123 | 52.8% |

---

## PART 10: BOTTOM LINE

**The current bot is better than V17** (+119.60 vs +3.65 bb/100 vs k=3 on same 1000-deal seed range) but **still has significant weaknesses**:

| Weakness | Severity | Impact |
|----------|----------|--------|
| bb/100 variance vs thinking opponents | Critical | -138 to +287 bb/100 vs k=3 |
| Showdown WR vs thinking opponents (39.8-41.7%) | Critical | Losing most showdowns vs k=3/k=4 |
| OOP vs tight opponents (seat 1 loses to k=4) | Critical | -274 bb seat 1 vs k=4 |
| No preflop position adjustment | High | Seat 1 preflop leaks |
| Pot-odds folding only for bets > pot | High | Calls too much vs small value bets |
| No calling-station detection | Medium | Bluffs vs never-fold opponents |
| Dead `spr` variable | Low | Code quality |

**Top 3 fixes needed:**
1. **Showdown value assessment** — don't get to showdown with weak hands vs thinking opponents
2. **Preflop position adjustment** — tighten OOP preflop
3. **Tighter SPR commitment** — reduce over-committing in big pots

All weaknesses documented here are in `bots/solver.py`. The code changes are committed at `ddf11c1` on branch `safety-improvements` and pushed to https://github.com/hmuni-max/FullHouse-Poker-Bot.git
