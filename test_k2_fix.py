"""Quick smoke test vs k=2 maniac to verify the regression fix."""
import sys
import time
from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE, View
from bots.solver import Bot
from bots.base import baseline as base_fn


def step_call(s, x):
    result = step(s, x, STACK)
    if isinstance(result, tuple) and len(result) == 2:
        return result[0]
    return result


def play_hand(d, bot_seat, bot, opp_strategy=2):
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
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    bot = Bot(mode=2, seconds=0, seed=7421)
    total = 0.0
    t0 = time.perf_counter()
    for i in range(n):
        d = deal(i)
        r0 = play_hand(d, 0, bot, 2)
        r1 = play_hand(d, 1, bot, 2)
        total += r0 + (-r1)
    elapsed = time.perf_counter() - t0
    print(f"k=2 maniac: {n} deals, total_bb={total:+.1f}, bb/100={total/n*100:+.1f}, elapsed={elapsed:.1f}s")
