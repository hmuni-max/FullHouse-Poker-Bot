"""K=1 diagnostic: detailed street-by-street vs passive check/call opponent.

Compares current (remediated) bot action frequencies vs k=1 to identify
where the -1.5 bb/100 degradation comes from.
"""

import sys
import time

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE
from bots.solver import Bot
from engine import View
from bots.base import baseline as base_fn


def step_call(s, x):
    result = step(s, x, STACK)
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):
        return result[0]
    return result


def play_hand_detailed(d, bot_seat, bot):
    """Returns per-street bb delta and action counts for the bot."""
    s = INITIAL
    history = ()
    street_bb = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
    street_hands = {0: 0, 1: 0, 2: 0, 3: 0}
    actions_by_street = {0: {}, 1: {}, 2: {}, 3: {}}
    prev_high = 0

    while s[3] < 4:
        p = s[2]
        street_hands[s[3]] += 1
        high_before = max(s[0], s[1])
        hole = (int(d[p * 2]), int(d[p * 2 + 1]))
        board = tuple(int(d[4 + i]) for i in range(VISIBLE[s[3]]))

        if p == bot_seat:
            v = View(s, hole, board, history)
            x = int(bot.act(v))
            # Record bot action
            cost, lo = limits(s)
            if x == -1:
                action_name = "fold"
            elif x == 0:
                action_name = "check_call"
            elif x > 0:
                action_name = f"bet_{x}"
            else:
                action_name = f"unknown_{x}"
            actions_by_street[s[3]][action_name] = (
                actions_by_street[s[3]].get(action_name, 0) + 1
            )
        else:
            x = int(base_fn(s, d, 1))  # k=1 passive

        history = history + (x,)
        street_now = s[3]
        s = step_call(s, x)
        high_after = max(s[0], s[1])
        street_bb[street_now] += high_after - high_before

    return payoff(s, d), street_bb, street_hands, actions_by_street


def run(n_deals, seed_offset=0):
    bot = Bot(mode=2, seconds=0, seed=7421)
    total_bb = 0.0
    agg_street_bb = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
    agg_street_hands = {0: 0, 1: 0, 2: 0, 3: 0}
    agg_actions = {0: {}, 1: {}, 2: {}, 3: {}}

    for i in range(n_deals):
        d = deal(seed_offset + i)
        for seat in (0, 1):
            net_bb, street_bb, street_hands, actions = play_hand_detailed(
                d, seat, bot
            )
            # Bot's perspective: net_bb is seat-0 perspective; flip for seat 1
            bot_net = net_bb if seat == 0 else -net_bb
            total_bb += bot_net
            for st in range(4):
                agg_street_bb[st] += street_bb.get(st, 0)
                agg_street_hands[st] += street_hands.get(st, 0)
                for action, count in actions.get(st, {}).items():
                    agg_actions[st][action] = agg_actions[st].get(action, 0) + count

    bb100 = total_bb / n_deals * 100
    return {
        "bb100": bb100,
        "total_bb": total_bb,
        "street_bb": agg_street_bb,
        "street_hands": agg_street_hands,
        "actions": agg_actions,
    }


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    r = run(n, seed_offset)
    print(f"K=1 diagnostic: {n} deals, seed offset {seed_offset}")
    print(f"  bb/100:         {r['bb100']:+.2f}")
    print(f"  Total bb:       {r['total_bb']:+.1f}")
    print()
    print("  Street BB breakdown (bot perspective):")
    names = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
    for st in range(4):
        h = r["street_hands"][st]
        if h > 0:
            print(f"    {names[st]:9s}: {r['street_bb'][st]:+9.1f} bb over {h} hand-streets ({r['street_bb'][st]/h:+.3f} bb/h-street)")
    print()
    print("  Bot action counts:")
    for st in range(4):
        if r["street_hands"][st] == 0:
            continue
        print(f"    {names[st]}:")
        total_actions = sum(r["actions"][st].values())
        for action, count in sorted(r["actions"][st].items()):
            print(f"      {action:14s}: {count:4d} ({count/total_actions*100:5.1f}%)")
