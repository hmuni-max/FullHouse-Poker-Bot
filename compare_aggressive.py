"""Compare original vs improved poker Bot against AGGRESSIVE opponents.

Uses baseline strategies that actually bet and raise:
- k=3: equity-based betting (bets with strong hands)
- k=0: random (raises sometimes)

Reports bb/100 and win rate for each version on the same deals.

Usage:
    python compare_aggressive.py <baseline_k> <n_deals> [seed_offset]
"""

import sys
import time

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE
from bots.solver import Bot
from engine import View
from bots.base import baseline as base_fn


def step_call(s, x):
    """Call step() handling both old (state) and new ((state, err)) return types."""
    try:
        result = step(s, x, STACK)
    except TypeError:
        result = step(s, x)
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):
        return result[0]
    return result


def play_hand(d, bot_seat, bot, opp_strategy=3):
    """Play one hand with Bot at bot_seat vs baseline at other seat.
    Returns net bb for seat 0."""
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
        s = step_call(s, x)
    return payoff(s, d)


if __name__ == "__main__":
    opp_k = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    seed_offset = int(sys.argv[3]) if len(sys.argv) > 3 else 0

    bot = Bot(mode=2, seconds=0, seed=7421)

    total_bb = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0

    t0 = time.perf_counter()
    for i in range(n):
        d = deal(seed_offset + i)
        r0 = play_hand(d, 0, bot, opp_strategy=opp_k)
        r1 = play_hand(d, 1, bot, opp_strategy=opp_k)
        net = r0 + (-r1)
        total_bb += net
        if net > 0:
            hands_won += 1
        elif net < 0:
            hands_lost += 1
        else:
            hands_tied += 1

    elapsed = time.perf_counter() - t0
    bb100 = total_bb / n * 100
    win_rate = hands_won / n * 100

    print(f"Version:         {'IMPROVED (current)'}")
    print(f"Opponent k:      {opp_k} ({'equity-based bettor' if opp_k == 3 else 'random'})")
    print(f"Deals:           {n}")
    print(f"Seed offset:     {seed_offset}")
    print(f"Total bb:        {total_bb:+.2f}")
    print(f"bb/100:          {bb100:+.4f}")
    print(f"Win rate:        {win_rate:.2f}%  ({hands_won}W / {hands_lost}L / {hands_tied}T)")
    print(f"Elapsed:         {elapsed:.1f}s")
    print(f"Hands/sec:       {n * 2 / elapsed:.0f}")
