"""Exhaustive weakness analysis test harness for the poker bot.

Tests against all baseline opponents with detailed per-street,
per-situation, and per-action-type breakdowns.

Usage:
    python exhaustive_test.py [n_deals] [seed_offset]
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
    1: "passive_check_call",
    2: "always_bet",
    3: "equity_bettor",
    4: "conservative_equity",
}


def step_call(s, x):
    try:
        result = step(s, x, STACK)
    except TypeError:
        result = step(s, x)
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):
        return result[0]
    return result


def play_hand_detailed(d, bot_seat, bot, opp_strategy=3):
    """Play one hand with detailed per-street tracking.

    Returns:
        net_bb: net bb for seat 0
        street_results: dict street -> {'bb_won': float, 'hands': int, 'wins': int}
        showdown_info: dict with showdown results
        action_counts: dict of actions taken by bot per street
    """
    s = INITIAL
    history = ()
    street_bb = defaultdict(float)  # bb won/lost per street (pot delta at street end)
    street_hands = defaultdict(int)  # number of hands reaching each street
    bot_actions = defaultdict(lambda: defaultdict(int))  # street -> action -> count
    prev_high = 0

    while s[3] < 4:
        p = s[2]
        hole = (int(d[p * 2]), int(d[p * 2 + 1]))
        board = tuple(int(d[4 + i]) for i in range(VISIBLE[s[3]]))

        street_hands[s[3]] += 1
        high_before = max(s[0], s[1])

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
                action_name = f"bet_raise_{x}"
            else:
                action_name = f"unknown_{x}"
            bot_actions[s[3]][action_name] += 1
        else:
            x = int(base_fn(s, d, opp_strategy))

        history = history + (x,)
        s = step_call(s, x)

        high_after = max(s[0], s[1])
        street_bb[s[3]] += high_after - high_before

    # Final payoff
    net_bb = payoff(s, d)

    # Showdown info
    showdown_info = None
    if s[3] == 4 and s[6] == 0:  # showdown reached, no fold
        d_show = np.zeros(9, np.int64)
        d_show[0], d_show[1] = int(d[0]), int(d[1])
        d_show[2], d_show[3] = int(d[2]), int(d[3])
        d_show[4:9] = [int(d[4]), int(d[5]), int(d[6]), int(d[7]), int(d[8])]
        r0 = rank_from_engine(d_show, 0)
        r1 = rank_from_engine(d_show, 1)
        showdown_info = {
            "seat0_rank": int(r0),
            "seat1_rank": int(r1),
            "seat0_won": r0 > r1,
            "seat1_won": r1 > r0,
            "tie": r0 == r1,
        }

    return net_bb, dict(street_bb), dict(street_hands), dict(bot_actions), showdown_info


def rank_from_engine(d, p):
    """Quick rank using engine.rank - we need to import it."""
    from engine import rank
    return rank(d, p)


def run_exhaustive_matchup(opp_k, n_deals, seed_offset, bot_seed=7421):
    """Run exhaustive matchup with detailed tracking."""
    bot = Bot(mode=2, seconds=0, seed=bot_seed)

    total_bb = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0

    # Aggregate street results
    street_bb_total = defaultdict(float)
    street_hands_total = defaultdict(int)
    bot_action_counts = defaultdict(lambda: defaultdict(int))

    showdown_stats = {"total": 0, "seat0_won": 0, "seat1_won": 0, "tie": 0}

    # Street transition analysis: did bot win when reaching each street?
    street_wins = defaultdict(int)
    street_reaches = defaultdict(int)

    t0 = time.perf_counter()
    for i in range(n_deals):
        d = deal(seed_offset + i)
        net_bb, street_bb, street_hands, bot_actions, showdown_info = play_hand_detailed(
            d, 0, bot, opp_strategy=opp_k
        )

        # Also play from seat 1 for symmetry
        net_bb2, street_bb2, street_hands2, bot_actions2, showdown_info2 = play_hand_detailed(
            d, 1, bot, opp_strategy=opp_k
        )

        # Combined result: bot's net from both seats
        # net_bb is from seat 0 perspective when bot is seat 0
        # net_bb2 is from seat 0 perspective when bot is seat 1 (so bot's result = -net_bb2)
        bot_net = net_bb + (-net_bb2)
        total_bb += bot_net

        if bot_net > 0:
            hands_won += 1
        elif bot_net < 0:
            hands_lost += 1
        else:
            hands_tied += 1

        # Aggregate street data
        for street in range(4):
            street_bb_total[street] += street_bb.get(street, 0) + street_bb2.get(street, 0)
            street_hands_total[street] += street_hands.get(street, 0) + street_hands2.get(street, 0)

            for action, count in bot_actions.get(street, {}).items():
                bot_action_counts[street][action] += count
            for action, count in bot_actions2.get(street, {}).items():
                bot_action_counts[street][action] += count

        # Showdown stats
        if showdown_info:
            showdown_stats["total"] += 1
            if showdown_info["seat0_won"]:
                showdown_stats["seat0_won"] += 1
            elif showdown_info["seat1_won"]:
                showdown_stats["seat1_won"] += 1
            else:
                showdown_stats["tie"] += 1
        if showdown_info2:
            showdown_stats["total"] += 1
            if showdown_info2["seat0_won"]:
                showdown_stats["seat0_won"] += 1
            elif showdown_info2["seat1_won"]:
                showdown_stats["seat1_won"] += 1
            else:
                showdown_stats["tie"] += 1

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
        "street_bb": dict(street_bb_total),
        "street_hands": dict(street_hands_total),
        "bot_actions": {str(k): dict(v) for k, v in bot_action_counts.items()},
        "showdown_stats": showdown_stats,
        "elapsed": elapsed,
        "hands_per_sec": n_deals * 2 / elapsed if elapsed > 0 else 0,
    }


def main():
    n_deals = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed_offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    results = {}

    for k in (0, 1, 2, 3, 4):
        print(f"\n{'='*70}")
        print(f"Testing vs k={k} ({K_NAMES[k]}) — {n_deals} deals, seed {seed_offset}")
        print(f"{'='*70}")
        r = run_exhaustive_matchup(k, n_deals, seed_offset)
        results[k] = r

        print(f"  Total bb:        {r['total_bb']:+.2f}")
        print(f"  bb/100:          {r['bb100']:+.4f}")
        print(f"  Win rate:        {r['win_rate']:.2f}% ({r['hands_won']}W / {r['hands_lost']}L / {r['hands_tied']}T)")
        print(f"  Elapsed:         {r['elapsed']:.1f}s")

        # Street breakdown
        print(f"\n  Street BB breakdown:")
        street_names = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
        for street in range(4):
            sbb = r["street_bb"].get(street, 0)
            sh = r["street_hands"].get(street, 0)
            if sh > 0:
                print(f"    {street_names[street]:10s}: {sbb:+8.2f} bb over {sh} hand-streets ({sbb/sh:+.3f} bb/hand-street)")

        # Showdown stats
        sd = r["showdown_stats"]
        if sd["total"] > 0:
            sd_win_rate = sd["seat0_won"] / sd["total"] * 100
            print(f"\n  Showdown:        {sd['total']} total, seat0 wins {sd['seat0_won']} ({sd_win_rate:.1f}%), seat1 wins {sd['seat1_won']}, ties {sd['tie']}")

    # Save results
    output = {
        "n_deals": n_deals,
        "seed_offset": seed_offset,
        "results": {str(k): v for k, v in results.items()},
    }
    with open("exhaustive_test_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to exhaustive_test_results.json")


if __name__ == "__main__":
    main()
