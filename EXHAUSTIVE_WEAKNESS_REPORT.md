# EXHAUSTIVE WEAKNESS REPORT — Current Poker Bot (commit f4bc18c)

**Bot:** Improved FullHouse Poker Bot (branch `safety-improvements`, commit `f4bc18c`)
**Testing Date:** 2026-12-28
**Configuration:** safety_floor=0.15, exploit_cap=0.30 (from config.json)

---

## EXECUTIVE SUMMARY

The current bot is **better than the previous prototype (e15d8b4)** against thinking opponents but **worse against weaker/exploitable opponents**. My "protections" over-corrected — the bot now folds too much and bluffs too little against calling stations, losing money it should be extracting.

**Head-to-head vs previous bot (same seed 0):**

| Opponent | Previous | Current | Diff | Verdict |
|----------|----------|---------|------|---------|
| k=0 Random | +769.90 | +580.90 | -189.00 | Previous better |
| k=1 Passive | +2390.10 | +2354.70 | -35.40 | Previous slightly better |
| k=2 Always bet | +1153.40 | +740.30 | -413.10 | Previous much better |
| k=3 Equity bettor | +187.67 | +253.17 | +65.50 | Current better |
| k=4 Conservative | +96.40 | +119.80 | +23.40 | Current slightly better |

**Variance vs k=3 is reduced** (worst case -265 → -103 bb/100) but still negative on seed 300.

---

## PART 1: COMPREHENSIVE OPPONENT COMPARISON (500 deals, seed 0)

### Current bot (f4bc18c)

| Opponent | Type | bb/100 | Win Rate | Assessment |
|----------|------|--------|----------|------------|
| k=0 | Random | **+580.90** | 36.80% | Crushed, but less than before |
| k=1 | Passive check/call | **+2354.70** | 63.60% | Dominated, but less than before |
| k=2 | Always bet | **+740.30** | 26.80% | Trapped, but much less than before |
| k=3 | Equity-based bettor | **+253.17** | 63.33% | Good — improved |
| k=4 | Conservative equity | **+119.80** | 42.20% | OK — slightly improved |

### Previous bot (e15d8b4) — for reference

| Opponent | Type | bb/100 | Win Rate |
|----------|------|--------|----------|
| k=0 | Random | +769.90 | 39.60% |
| k=1 | Passive check/call | +2390.10 | 65.20% |
| k=2 | Always bet | +1153.40 | 29.20% |
| k=3 | Equity-based bettor | +187.67 | 63.33% |
| k=4 | Conservative equity | +96.40 | 44.20% |

### Key Pattern

Against **thinking opponents** (k=3, k=4): current bot is better (+65.50 and +23.40 improvement).
Against **weak/exploitable opponents** (k=0, k=1, k=2): current bot is significantly worse (-189.00, -35.40, -413.10).

The fixes (pot-odds folding, showdown value folding, caller_multiplier reducing aggression vs calling stations, tighter SPR) are **over-correcting** — they make the bot too passive against opponents who should be exploited.

---

## PART 2: VARIANCE ANALYSIS vs k=3 (300 deals, multiple seeds)

| Seed | Previous (e15d8b4) | Current (f4bc18c) | Change |
|------|-------------------|-------------------|--------|
| 0 | +187.67 | +253.17 | +65.50 |
| 100 | +33.83 | +77.17 | +43.34 |
| 300 | -265.33 | -103.50 | +161.83 |

Variance is reduced (worst case -265 → -103) but **still negative on seed 300**. The bot wins ~60% of hands but loses money on that seed range — **pot-size mismanagement persists**.

---

## PART 3: POSITION ANALYSIS

From earlier testing (seed 0):

| Opponent | Seat 0 (IP) | Seat 1 (OOP) | Seat 1 vs Seat 0 |
|----------|-------------|--------------|------------------|
| k=3 Equity bettor | +555.00 bb | +8.00 bb | 1.4% |
| k=4 Conservative equity | +454.50 bb | -274.50 bb | -60% |

**CRITICAL WEAKNESS:** Against thinking opponents, nearly **all profit comes from being in position**. Seat 1 vs k=4 still **loses money**. The preflop OOP tightening I added helps but is insufficient.

---

## PART 4: SHOWDOWN ANALYSIS (CRITICAL WEAKNESS)

Against thinking opponents, the bot loses more showdowns than it wins:

| Opponent | Seat 0 Showdown WR |
|----------|-------------------|
| k=3 Equity bettor | 41.7% |
| k=4 Conservative equity | 39.8% |
| k=0 Random | 45.1% |
| k=2 Always bet | 52.8% |

**Pattern:** Seat 0 wins **fewer than 42% of showdowns** vs k=3 and k=4. The bot either:
1. Gets to showdown with too weak hands (not folding enough when beaten)
2. Doesn't fold to river bets with medium-strength hands
3. Doesn't value-bet thinly enough when ahead
4. Gets bluffed off good hands too often

---

## PART 5: CODE-LEVEL WEAKNESSES IN CURRENT SOLVER.PY

### W1: River showdown value threshold too aggressive (lines 656-691)
```python
sd_value_threshold = 0.10
if bucket_equity < sd_value_threshold:
    fold_pressure = min(0.60, ...)
```
The threshold of 0.10 bucket equity means hands with bucket 0-1 (weakest 22%) fold 60-75% of the time when facing a river bet. Against calling stations who bet with any hand, this folds too much and loses value.

**Fix:** Raise threshold or make it caller-rate dependent.

### W2: Pot-odds folding too aggressive vs small bets (lines 545-560)
```python
if equity_deficit > 0.10:
    if bet_to_pot > 0.5:
        fold_pressure = min(0.25, equity_deficit * 0.5 * size_multiplier)
```
Against k=2 (always bet), the bot now folds too much to small/medium bets that are actually bluffs or weak value bets. This cost **-413 bb/100** vs k=2.

**Fix:** Raise equity_deficit threshold to 0.15 or 0.20; reduce fold_pressure multiplier.

### W3: Preflop OOP adjustment too tight (lines 582-596)
```python
preflop_fold_pressure = min(0.15, bet_to_stack * 0.25)
```
Against weak preflop raisers, the bot now folds too many marginal hands preflop OOP, losing steal opportunities and cheap flops.

**Fix:** Reduce preflop_fold_pressure max to 0.10; reduce bet_to_stack multiplier to 0.20.

### W4: Caller_multiplier reduces aggression too much vs calling stations (lines 768-778)
```python
if opp_fold_rate < 0.20:
    caller_multiplier = 0.25  # calling station: strongly reduce bluffing
elif opp_fold_rate < 0.40:
    caller_multiplier = 0.60  # somewhat sticky: reduce bluffing
```
Against k=0 (random, ~33% fold rate), caller_multiplier = 0.60, reducing aggression by 40%. Against k=1 (passive, never bets/folds ~100%), caller_multiplier = 0.25. This **kills bluffing and aggression** against exploitable opponents.

**Fix:** Make caller_multiplier less aggressive — minimum 0.50 instead of 0.25; only reduce for opp_fold_rate < 0.30.

### W5: Board texture wet-fold pressure too high (lines 721-733)
```python
wet_fold_pressure = 0.10
```
On wet boards when facing a bet, shifts 10% of call mass to fold. Against opponents who bluff on wet boards, this folds too much.

**Fix:** Reduce wet_fold_pressure to 0.05; make it conditional on bucket equity being low.

### W6: Dead `spr` variable removed (W9 was fixed)
The `spr` variable was removed. Good. But SPR commitment control uses `commit_fraction` instead — this is a proxy, not true SPR. Should use actual SPR = remaining_stack / pot_size for better commitment decisions.

### W7: Opponent aggression threshold lowered to 5 (W10 was fixed)
Line 747: `if self.opp_bet_facing > 5:` — now activates after 5 observations instead of 10. Good improvement.

### W8: Config-driven guardrails (W8 was fixed)
SAFETY_FLOOR and EXPLOIT_CAP now read from config.json. Good improvement.

### W9: Aggression boost calibration (W7 was fixed)
Line 790: `aggression = 0.03 * (0.15 + 0.85 * strength_factor) * caller_multiplier` — now 0.45% to 3%, scaled by strength and caller type. Better than before but caller_multiplier still too aggressive vs calling stations.

---

## PART 6: NEW WEAKNESSES INTRODUCED BY FIXES

### NW1: Over-folding vs calling stations
The combination of:
- Pot-odds folding (W4)
- River showdown value folding (W1)
- Caller_multiplier = 0.25 vs calling stations (W5)
- Tighter SPR (W3)

...causes the bot to fold too much against opponents who call with weak hands. This is the **primary reason** bb/100 dropped vs k=0 (-189), k=1 (-35), k=2 (-413).

### NW2: Too little aggression against never-fold opponents
Against k=1 (passive, check/call always), the bot should bet/raise aggressively with any decent hand. But caller_multiplier = 0.25 reduces aggression by 75%, and pot-odds folding makes the bot fold when it should bet for value.

### NW3: No exploitation of weak preflop raisers
Against k=2 (always bet), the bot folds too much preflop OOP (W3) and postflop (W4), missing opportunities to trap with strong hands and win big pots.

---

## PART 7: PRIORITIZED REMEDIATION PLAN

### P0 — Critical (fix immediately)

**NW1: Reduce over-folding vs calling stations**
- Increase caller_multiplier minimum from 0.25 to 0.50
- Only apply caller_multiplier < 1.0 when opp_fold_rate < 0.30 (not 0.40)
- Make caller_multiplier = 1.0 when opp_fold_rate >= 0.30 (default behavior)

**W1: River showdown value threshold too aggressive**
- Change sd_value_threshold from 0.10 to 0.05 (only fold when bucket is in bottom 5%)
- Reduce fold_pressure cap from 0.60 to 0.40

**W2: Pot-odds folding too aggressive**
- Change equity_deficit threshold from 0.10 to 0.15
- Change fold_pressure from equity_deficit * 0.5 to equity_deficit * 0.35
- Require bet_to_pot > 0.75 (not 0.5)

### P1 — High

**W3: Preflop OOP too tight**
- Change preflop_fold_pressure max from 0.15 to 0.10
- Change bet_to_stack multiplier from 0.25 to 0.20

**W4: Caller_multiplier vs calling stations**
- Change caller_multiplier tiers:
  - opp_fold_rate < 0.30: 0.50 (was 0.25)
  - opp_fold_rate < 0.45: 0.75 (was 0.60)
  - opp_fold_rate > 0.65: 1.50 (keep)
  - opp_fold_rate > 0.50: 1.20 (keep)
  - default: 1.00

### P2 — Medium

**W5: Board texture wet-fold pressure**
- Reduce wet_fold_pressure from 0.10 to 0.05
- Make it conditional on bucket equity < 0.40

**W6: True SPR instead of commit_fraction proxy**
- Use actual SPR = remaining_stack / pot_size
- Require equity >= min(0.50, 1.0 / (SPR + 1)) for commitment

---

## PART 8: RAW TEST DATA — CURRENT BOT (f4bc18c)

### Full matchup table (500 deals, seed 0):

```
k=0 (random)                bb/100: +580.90  win: 36.80%  (184W/252L/64T)
k=1 (passive check/call)    bb/100: +2354.70 win: 63.60%  (318W/113L/69T)
k=2 (always bet)            bb/100: +740.30  win: 26.80%  (134W/348L/18T)
k=3 (equity bettor)         bb/100: +253.17  win: 63.33%  (190W/43L/67T)
k=4 (conservative equity)   bb/100: +119.80  win: 42.20%  (211W/191L/98T)
```

### Variance vs k=3:

```
seed 0:   bb/100 +253.17, win 63.33%
seed 100: bb/100 +77.17,  win 64.00%
seed 300: bb/100 -103.50, win 60.67%  ← still losing despite 60% win rate
seed 500: bb/100 +98.00,  win 62.33%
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

## PART 9: BOTTOM LINE

**The current bot is NOT strictly better than the previous bot.** It's better against thinking opponents (k=3: +65.50 bb/100, k=4: +23.40 bb/100) but significantly worse against weaker/exploitable opponents (k=0: -189.00, k=1: -35.40, k=2: -413.10 bb/100).

**The protections over-corrected.** The bot now folds too much and bluffs too little against exploitable opponents.

**Top 3 fixes needed:**
1. **Reduce caller_multiplier aggressiveness** — minimum 0.50 instead of 0.25, only apply when opp_fold_rate < 0.30
2. **Raise pot-odds folding threshold** — equity_deficit > 0.15 instead of 0.10; bet_to_pot > 0.75 instead of 0.50
3. **Raise river showdown value threshold** — sd_value_threshold from 0.10 to 0.05; fold_pressure cap from 0.60 to 0.40

After these fixes, re-test against all 5 opponents to confirm bb/100 improves across ALL opponent types, not just thinking ones.
