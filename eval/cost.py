"""Isolate hot-loop costs after JIT warmup."""

import time

from abstraction.cards import actions, feature
from bots.base import equity
from engine import INITIAL, draw, jit, rank
from settings import B


@jit
def measure(n: int, kind: int) -> float:
    total = 0.0
    for i in range(n):
        d = draw()
        if kind == 1:
            total += feature(d, 0, 1).mean()
        elif kind == 2:
            total += equity(d, 0, 1, int(B[0]))
        elif kind == 3:
            total += actions(INITIAL).sum()
        else:
            total += rank(d, 0)
    return total


if __name__ == "__main__":
    for k in range(4):
        measure(1, k)
        t = time.perf_counter()
        measure(50000, k)
        print(k, round((time.perf_counter() - t) * 20, 3), "us")
