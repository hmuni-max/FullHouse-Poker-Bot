"""V17 vs all baseline opponents at seed 0 (300 deals each, both seats).

Imports V17's engine/solver/base by placing /tmp/original-bot-test first on sys.path,
so V17's own engine, settings, and blueprint are used. Mirrors comprehensive_test.py
so numbers are directly comparable to the current bot.

Usage:
    python v17_compare.py [n_deals] [seed_offset]
"""

import sys
import time

sys.path.insert(0, "/tmp/original-bot-test")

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


def play_hand(d, bot_seat, bot, opp_strategy=3):
    s = INITIAL
    history = ()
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
        res = step(s, x, STACK)
        s = res[0] if isinstance(res, tuple) and len(res) == 2 else res
    return payoff(s, d)


def run_matchup(opp_k, n_deals, seed_offset, bot_seed=7421):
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
        r0 = play_hand(d, 0, bot, opp_strategy=opp_k)
        r1 = play_hand(d, 1, bot, opp_strategy=opp_k)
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
    }


def main():
    n_deals = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    results = []
    for k in (0, 1, 2, 3, 4):
        print(f"\n{'='*60}")
        print(f"V17 vs k={k} ({K_NAMES[k]})")
        print(f"{'='*60}", flush=True)
        r = run_matchup(k, n_deals, seed_offset)
        results.append(r)
        print(f"  bb/100:          {r['bb100']:+8.2f}", flush=True)
        print(f"  Win rate:        {r['win_rate']:6.2f}%  ({r['hands_won']}W / {r['hands_lost']}L / {r['hands_tied']}T)", flush=True)
        print(f"  Seat 0 (IP):     {r['seat0_total_bb']:+8.2f} bb   Seat 1 (OOP): {r['seat1_total_bb']:+8.2f} bb", flush=True)
        print(f"  Elapsed:         {r['elapsed']:.1f}s", flush=True)
    print(f"\n{'='*60}")
    print("V17 SUMMARY")
    print(f"{'='*60}")
    for r in results:
        print(f"  k={r['opp_k']:d} ({r['opp_name']:<28s}) bb/100: {r['bb100']:+8.2f}  win: {r['win_rate']:6.2f}%", flush=True)


if __name__ == "__main__":
    main()
