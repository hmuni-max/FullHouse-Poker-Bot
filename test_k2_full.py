"""Full test vs all opponents after k=2 maniac fix. Calls observe() between hands so opponent model updates."""
import sys
import time
import json
from engine import INITIAL, STACK, deal, limits, payoff, step, VISIBLE, View
from bots.solver import Bot
from bots.base import baseline as base_fn


K_NAMES = {
    0: "random",
    1: "passive (check/call)",
    2: "aggressive bettor",
    3: "equity-based bettor",
    4: "conservative equity",
}


def step_call(s, x):
    result = step(s, x, STACK)
    if isinstance(result, tuple) and len(result) == 2:
        return result[0]
    return result


def play_hand(d, bot_seat, bot, opp_strategy=2):
    """Play one hand. Returns (net_bb_for_seat_0, history)."""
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
    return payoff(s, d), history


def run_matchup(opp_k, n_deals, seed_offset=0, bot_seed=7421):
    bot = Bot(mode=2, seconds=0, seed=bot_seed)
    total_bb = 0.0
    seat0_total = 0.0
    seat1_total = 0.0
    hands_won = 0
    hands_lost = 0
    hands_tied = 0
    t0 = time.perf_counter()
    for i in range(n_deals):
        d = deal(seed_offset + i)
        r0, h0 = play_hand(d, 0, bot, opp_k)
        bot.observe(h0, 0)
        r1, h1 = play_hand(d, 1, bot, opp_k)
        bot.observe(h1, 1)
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
        "bb100": bb100,
        "win_rate": win_rate,
        "seat0_total_bb": seat0_total,
        "seat1_total_bb": seat1_total,
        "elapsed": elapsed,
    }


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    results = []
    for k in (0, 1, 2, 3, 4):
        r = run_matchup(k, n, 0)
        results.append(r)
        print(f"k={k} ({r['opp_name']:<28s}) bb/100: {r['bb100']:+8.2f}  win: {r['win_rate']:6.2f}%  seat0: {r['seat0_total_bb']:+8.1f}  seat1: {r['seat1_total_bb']:+8.1f}  {r['elapsed']:.1f}s", flush=True)

    print(f"\n{'='*60}")
    print("SUMMARY (after k=2 maniac fix, with observe())")
    print(f"{'='*60}")
    avg = sum(r["bb100"] for r in results) / len(results)
    for r in results:
        print(f"  k={r['opp_k']:d} ({r['opp_name']:<28s}) bb/100: {r['bb100']:+8.2f}")
    print(f"  Average bb/100: {avg:+8.2f}")

    with open("k2_fix_test_results.json", "w") as f:
        json.dump({"n_deals": n, "results": results}, f, indent=2)
