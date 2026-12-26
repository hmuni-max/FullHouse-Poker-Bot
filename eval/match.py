"""Duplicate-deal paired inference."""

import time

import numpy as np

from bots.base import baseline
from engine import INITIAL, STACK, deal, jit, payoff, step


@jit
def pairs(n: int, seed: int, a: int, b: int) -> np.ndarray:
    out = np.zeros(n)
    for i in range(n):
        d = deal(seed + i)
        for seat in range(2):
            s = INITIAL
            while s[3] < 4:
                s, _ = step(s, baseline(s, d, a if s[2] == seat else b), STACK)
            out[i] += (1 - 2 * seat) * payoff(s, d) / 2
    return out


def report(x: np.ndarray) -> tuple:
    y = x * 100
    m = y.mean()
    h = 1.96 * y.std(ddof=1) / np.sqrt(len(y))
    return tuple(round(float(z), 2) for z in (m, m - h, m + h))


if __name__ == "__main__":
    pairs(1, 1, 1, 1)
    for k in range(5):
        t = time.perf_counter()
        print(k, report(pairs(10000, 7421, 1, k)), time.perf_counter() - t)
