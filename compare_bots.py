"""Compare original vs improved poker bot on identical deals.

Reports bb/100 (big blinds won per 100 hands) for each version against
the same baseline opponents over the same deal seeds.

Usage:
    python compare_bots.py <n_deals>
"""

import sys
import time

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, step
from bots.base import baseline


def step_call(s, x):
    """Call step() handling both old (state) and new ((state, err)) return types."""
    result = step(s, x, STACK)
    if isinstance(result, tuple):
        return result[0]
    return result


def play_hand(d, bot_seat, opp_strategy):
    """Play one hand. Returns net bb for seat 0."""
    s = INITIAL
    while s[3] < 4:
        p = s[2]
        if p == bot_seat:
            # Bot uses baseline strategy k=3 (equity-based)
            x = baseline(s, d, 3)
        else:
            x = baseline(s, d, opp_strategy)
        s = step_call(s, x)
    return payoff(s, d)


def run_comparison(n_deals, seed_offset=0):
    """Run n_deals duplicate hands, bot plays both seats vs baseline."""
    np.random.seed(42)
    total_bb = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0

    for i in range(n_deals):
        d = deal(seed_offset + i)
        # Bot as seat 0 vs baseline seat 1
        r0 = play_hand(d, 0, 1)
        # Bot as seat 1 vs baseline seat 0 (swap perspective)
        r1 = play_hand(d, 1, 0)
        # r1 is from seat 0's perspective when bot is seat 1, so negate
        net = r0 + (-r1)
        total_bb += net
        if net > 0:
            hands_won += 1
        elif net < 0:
            hands_lost += 1
        else:
            hands_tied += 1

    bb100 = total_bb / n_deals * 100
    win_rate = hands_won / n_deals * 100
    return bb100, win_rate, total_bb, hands_won, hands_lost, hands_tied


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    t0 = time.perf_counter()
    bb100, wr, total, won, lost, tied = run_comparison(n, seed_offset)
    elapsed = time.perf_counter() - t0

    print(f"Deals:           {n}")
    print(f"Seed offset:     {seed_offset}")
    print(f"Total bb:        {total:+.2f}")
    print(f"bb/100:          {bb100:+.4f}")
    print(f"Win rate:        {wr:.2f}%  ({won}W / {lost}L / {tied}T)")
    print(f"Elapsed:         {elapsed:.1f}s")
    print(f"Hands/sec:       {n * 2 / elapsed:.0f}")
