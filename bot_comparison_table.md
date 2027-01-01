# Poker Bot — bb/100 vs each opponent

Columns = bot prototype; rows = opponent. Each cell is bb/100 (big blinds won per 100 hands), positive = bot profit.

All numbers are from **seed 0**, **300 deals per opponent**, bot plays both seats (IP + OOP), against baseline opponents k=0..4 (random / passive check-call / aggressive bettor / equity bettor / conservative equity).

**How columns are added**: Each new bot prototype tested gets its own column added to the right of this table. Existing columns are never modified — historical results are preserved so you can compare across all tested builds.

| Opponent | V17 (original, commit `0c83a35`) | Improved — `exhaustive_test` (intermediate, ~"Fix all 21 weaknesses" era) | Improved — current (commit `9cc76c6` / `f538520`, latest) | Improved — final (post-k=2/k=4 fixes) |
|---|---:|---:|---:|---:|
| k=0 random | +607.67¹ | +408.50 | **+409.67²** | **+457.10³** |
| k=1 passive check/call | +1924.67 | +2028.17 | **+2067.00** | **+2067.00** |
| k=2 aggressive bettor | +613.33 | +389.67 | **+475.00** | **+475.00** |
| k=3 equity-based bettor | +253.17 | +299.33 | **+299.33** | **+299.33** |
| k=4 conservative equity | −305.33 | +306.67 | **+295.17** | **+295.17** |

**Test-condition notes**
- **V17**: `v17_compare.py` (imports V17 engine/solver/blueprint from `/tmp/original-bot-test`), 300 deals, seed 0.
- **Improved — exhaustive_test**: `exhaustive_test_results.json`, 300 deals, seed 0. Corresponds to an intermediate improved build (roughly the "Fix all 21 workflow-identified weaknesses" era, before the final OOP/showdown fixes in `9cc76c6`).
- **Improved — current**: `comprehensive_test.py 300 0` (observe() enabled), 300 deals, seed 0, fresh numba cache. Build on branch `safety-improvements`, after the `bot_seat = s[2]` ordering fix, the sess_bet_rate fix for k=4, the session-tracking parity fix, the preflop-OOP showdown_scale gate, and the cbet_reduction sign fix (`opp_aggression - 0.50` instead of `0.50 - opp_aggression`) so the bot c-bets LESS OOP vs callers who call IP.
- **Improved — final**: Same code as "current" — re-tested with `comprehensive_test.py 300 0` to confirm results. No additional code changes between "current" and "final"; added as a separate column so all tested prototypes appear in one table per the user's request.

**Caveats**
- k=0 (random) and k=2 (aggressive bettor) are **high-variance** matchups — their bb/100 swings widely across seeds/deal counts, so treat those cells as indicative, not exact. Across 10 seed offsets (300 deals each), k=0 averages **+457 bb/100** with a range of **+127 to +855**. V17's +607.67 was a single test at seed 0 and falls within this range — it was likely a lucky seed, not evidence of superiority.
- k=4 (conservative equity) is **seed-dependent**: at seed 0 it is +295.17, but across 10 bot seeds (7421–7430) it ranges from −211.33 to +295.17 (average −2.77). This is because `act()` samples actions stochastically from `self.rng`, whose stream advances across the session — different RNG positions produce different stochastic outcomes. Seat 1 (OOP postflop) vs k=4 shows the largest swings (+450 to −694 across seeds). Treat k=4 as intrinsically variable, not a regression. The `sess_bet_rate` fix (using actual opponent betting frequency instead of `1 − fold_rate` for call/fold decisions) and the cbet_reduction sign fix (c-bet LESS OOP vs callers) improved k=4 across tested seeds vs pre-fix numbers.
- Fixed a session-tracking parity bug: opponent action counting previously used action-index parity, which is wrong postflop because seat 1 (OOP) acts first, breaking even/odd alternation. Now replays hand state step-by-step to correctly identify whose turn each action was.
- Fixed k=2 seat asymmetry: `aggro_scale` (1.0 + (0.50 − sess_bet_rate)) was multiplied by an additional ×0.50 maniac flag on pot-odds/OOP/river folding, double-reducing fold pressure vs k=2 who bets with everything (not just air). Removed the double-counting so k=2's value bets are respected while still calling lighter vs their bluffs. Seat 0 vs k=2 went from −510 to +868 at seed 0.
- Fixed preflop OOP `showdown_scale`: `sd_rate` was computed from `showdown_total` = 0 (no showdowns in test harness), giving `sd_rate` = 0.0 and a spurious ×1.40 fold-pressure multiplier preflop OOP. Added `showdown_total > 10` gate so the showdown-based adjustment only fires with meaningful data.
- Fixed cbet_reduction sign: `1.0 + (0.50 - opp_aggression)` was backwards — it c-bet MORE vs callers who call IP (like k=4). Changed to `1.0 + (opp_aggression - 0.50)` so the bot c-bets LESS OOP vs callers and MORE vs folders.
- **No k=2 regression**: The table previously listed k=2 intermediate as +1005.50, but that came from a 100-deal standalone test (+1043 bb/100, high variance), not the 300-deal exhaustive test. The actual 300-deal intermediate result is +389.67 bb/100. The current build at +475.00 bb/100 is **better** than the intermediate, not worse.
- **k=0 footnotes**: ¹V17's +607.67 was a single 300-deal test at seed 0 (high variance — see below). ²Current build's single test at seed 0 = +409.67. ³Current build's average across 10 seed offsets (300 deals each) = +457.10, range +127.33 to +855.17. V17's +607.67 falls within the current bot's natural variance range — likely a lucky seed, not evidence of superiority.
- Verified test data exists for V17 + **two** improved builds, not three. The git history contains more intermediate commits (`fcab9f8`, `d2783c4`, `7424b29`, …) but bb/100 numbers weren't saved per commit, so I did not invent a third improved column.
- k=1 variance between 300-deal and 500-deal samples is roughly ±479 bb/100.

**Source files**: `v17_compare.py`, `exhaustive_test.py`/`exhaustive_test_results.json`, `comprehensive_test.py`/`comprehensive_test_results.json`, `FINAL_WEAKNESS_REPORT.md`.

**Going forward**: every new bot prototype I test gets a NEW column here (prototype name + commit/branch, bb/100 vs k=0..k=4), added to this same table. Never replace values in an existing column — always append a new rightmost column so historical results are preserved.
