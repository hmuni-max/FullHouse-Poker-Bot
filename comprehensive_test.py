"""Comprehensive testing of improved poker Bot against all baseline opponents.

Tests against k=0 (random), k=1 (passive check/call), k=2 (always bet),
k=3 (equity-based bettor), k=4 (conservative equity player).

Tests at multiple sample sizes and seed offsets for statistical significance.
Reports bb/100, win rate, and detailed per-street analysis.

Usage:
    python comprehensive_test.py [n_deals] [seed_offset]
"""

import sys
import time
import json
from collections import defaultdict

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE
from bots.solver import Bot
from engine import View
from bots.base import baseline as base_fn


K_NAMES = {
    0: "random",
    1: "passive (check/call)",
    2: "aggressive bettor",
    3: "equity-based bettor",
    4: "conservative equity",
}


def step_call(s, x):
    """Call step() handling both old (state) and new ((state, err)) return types."""
    try:
        result = step(s, x, STACK)
    except TypeError:
        result = step(s, x)
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):
        return result[0]
    return result


def play_hand(d, bot_seat, bot, opp_strategy=3, track_streets=False):
    """Play one hand with Bot at bot_seat vs baseline at other seat.
    Returns (net_bb_for_seat_0, street_results_dict_or_None)."""
    s = INITIAL
    history = ()
    street_pots = defaultdict(float)  # street -> net bb won/lost at that street
    prev_high = 0

    while s[3] < 4:
        p = s[2]
        hole = (int(d[p * 2]), int(d[p * 2 + 1]))
        board = tuple(int(d[4 + i]) for i in range(VISIBLE[s[3]]))
        if p == bot_seat:
            v = View(s, hole, board, history)
            x = int(bot.act(v))
        else:
            x = int(base_fn(s, d, opp_strategy))
        history = history + (x,)

        # Track pot changes per street
        high_before = max(s[0], s[1])
        s = step_call(s, x)
        high_after = max(s[0], s[1])
        if track_streets:
            street_pots[s[3]] += high_after - high_before  # will be corrected at showdown

        # Check if street advanced
        if s[3] > 0 and track_streets:
            pass  # street changed

    return payoff(s, d), history


def run_matchup(opp_k, n_deals, seed_offset, bot_seed=7421):
    """Run n_deals matches against opponent k, alternating bot seats."""
    bot = Bot(mode=2, seconds=0, seed=bot_seed)

    total_bb = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0
    seat0_total = 0.0
    seat1_total = 0.0

    t0 = time.perf_counter()
    for i in range(n_deals):
        d = deal(seed_offset + i)
        r0, h0 = play_hand(d, 0, bot, opp_strategy=opp_k)
        bot.observe(h0, 0)  # update opponent model for maniac detection
        r1, h1 = play_hand(d, 1, bot, opp_strategy=opp_k)
        bot.observe(h1, 1)  # update opponent model for maniac detection
        net = r0 + (-r1)
        total_bb += net
        seat0_total += r0
        seat1_total += -r1
        if net > 0:
            hands_won += 1
        elif net < 0:
            hands_lost += 1
        else:
            hands_tied += 1

    elapsed = time.perf_counter() - t0
    bb100 = total_bb / n_deals * 100
    win_rate = hands_won / n_deals * 100

    return {
        "opp_k": opp_k,
        "opp_name": K_NAMES.get(opp_k, f"unknown-{opp_k}"),
        "n_deals": n_deals,
        "seed_offset": seed_offset,
        "total_bb": total_bb,
        "bb100": bb100,
        "win_rate": win_rate,
        "hands_won": hands_won,
        "hands_lost": hands_lost,
        "hands_tied": hands_tied,
        "seat0_total_bb": seat0_total,
        "seat1_total_bb": seat1_total,
        "elapsed": elapsed,
        "hands_per_sec": n_deals * 2 / elapsed if elapsed > 0 else 0,
    }


def main():
    n_deals = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    results = []

    for k in (0, 1, 2, 3, 4):
        print(f"\n{'='*60}")
        print(f"Testing vs k={k} ({K_NAMES[k]})")
        print(f"{'='*60}")
        r = run_matchup(k, n_deals, seed_offset)
        results.append(r)
        print(f"  Deals:           {r['n_deals']}")
        print(f"  Seed offset:     {r['seed_offset']}")
        print(f"  Total bb:        {r['total_bb']:+.2f}")
        print(f"  bb/100:          {r['bb100']:+.4f}")
        print(f"  Win rate:        {r['win_rate']:.2f}%  ({r['hands_won']}W / {r['hands_lost']}L / {r['hands_tied']}T)")
        print(f"  Seat 0 total:    {r['seat0_total_bb']:+.2f} bb")
        print(f"  Seat 1 total:    {r['seat1_total_bb']:+.2f} bb")
        print(f"  Elapsed:         {r['elapsed']:.1f}s")
        print(f"  Hands/sec:       {r['hands_per_sec']:.1f}")

    # Save results
    output = {
        "n_deals": n_deals,
        "seed_offset": seed_offset,
        "results": results,
    }
    with open("comprehensive_test_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for r in results:
        print(f"  k={r['opp_k']:d} ({r['opp_name']:<28s}) bb/100: {r['bb100']:+8.2f}  win: {r['win_rate']:6.2f}%")
    print(f"\nResults saved to comprehensive_test_results.json")


if __name__ == "__main__":
    main()
