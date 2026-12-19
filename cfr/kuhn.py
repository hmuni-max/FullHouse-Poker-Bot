"""Kuhn histories 0 empty, 1 check, 2 bet, 3 check-bet."""

from itertools import product

import numpy as np
from numba import njit

from cfr.core import choose, policy, update


@njit
def visit(h, d, t, reg, avg, it):
    p = int(h == 1 or h == 2)
    xs = np.arange(2)
    key = 3 * h + d[p]
    w = policy(reg[key], xs)
    pick = choose(w)
    if p != t:
        avg[key] += it * w
    v = np.zeros(2)
    win = 1 if d[t] > d[1 - t] else -1
    for j in range(2):
        if p != t and j != pick:
            continue
        if h == 0:
            v[j] = visit(1 + j, d, t, reg, avg, it)
        elif h == 1 and j:
            v[j] = visit(3, d, t, reg, avg, it)
        elif h == 1:
            v[j] = win
        elif j:
            v[j] = 2 * win
        else:
            v[j] = 1 if p != t else -1
    if p != t:
        return v[pick]
    return update(reg[key], w, v, xs)


@njit
def train(n, seed):
    np.random.seed(seed)
    reg = np.zeros((12, 2))
    avg = reg.copy()
    for i in range(1, n + 1):
        for t in range(2):
            visit(0, np.random.permutation(3), t, reg, avg, i)
    return avg[:, 1] / avg.sum(1)


def value(x: np.ndarray, y: np.ndarray) -> float:
    v = 0.0
    for a, b in product(range(3), repeat=2):
        if a == b:
            continue
        win = 1 if a > b else -1
        bet, probe, call, catch = x[a], y[3 + b], y[6 + b], x[9 + a]
        v += bet * (1 - call + 2 * win * call) + (1 - bet) * (
            (1 - probe) * win + probe * (2 * win * catch - 1 + catch)
        )
    return v / 6


def check(n: int, seed: int) -> tuple:
    w = train(n, seed)
    responses = [x[:3] + x + x[3:] for x in product((0, 1), repeat=6)]
    return value(w, w), (
        max(value(x, w) for x in responses) - min(value(w, x) for x in responses)
    ) / 2


if __name__ == "__main__":
    for n in (10000, 100000, 500000):
        print(n, check(n, 7421))
