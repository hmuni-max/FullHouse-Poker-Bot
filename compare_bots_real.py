"""Compare original vs improved poker Bot on identical deals.

Uses the actual bots.solver.Bot class against baseline opponents.
Reports bb/100 and win rate for each version on the same deals.

Usage:
    python compare_bots_real.py <n_deals> [seed_offset]
"""

import sys
import time

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE
from bots.solver import Bot
from engine import View
from bots.base import baseline as base_fn


def step_call(s, x):
    try:
        result = step(s, x, STACK)
    except TypeError:
        result = step(s, x)
    # New version returns (state, error_code); old version returns just state.
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):
        return result[0]
    return result


def play_hand(d, bot_seat, bot, opp_strategy=1):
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


try:
    step((1, 2, 0, 0, 0, 2, 0), 0, 200)
    _version = "IMPROVED (current)"
except TypeError:
    _version = "ORIGINAL (v17, commit 0c83a35)"


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    bot = Bot(mode=2, seconds=0, seed=7421)

    total_bb = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0

    t0 = time.perf_counter()
    for i in range(n):
        d = deal(seed_offset + i)
        bot_hole0 = (int(d[0]), int(d[1]))
        opp_hole0 = (int(d[2]), int(d[3]))

        # Bot as seat 0 vs baseline seat 1
        r0 = play_hand(d, 0, bot)

        # Reconstruct history for observe - we need to replay
        # Simpler: just track the net result
        # Bot as seat 1 vs baseline seat 0
        r1 = play_hand(d, 1, bot)

        # r1 is from seat 0's perspective when bot is seat 1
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
    print(f"Deals:           {n}")
    print(f"Seed offset:     {seed_offset}")
    print(f"Total bb:        {total_bb:+.2f}")
    print(f"bb/100:          {bb100:+.4f}")
    print(f"Win rate:        {win_rate:.2f}%  ({hands_won}W / {hands_lost}L / {hands_tied}T)")
    print(f"Elapsed:         {elapsed:.1f}s")
    print(f"Hands/sec:       {n * 2 / elapsed:.0f}")
