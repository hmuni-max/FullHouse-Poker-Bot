"""Common external sampling primitives."""

import numpy as np

from engine import jit


@jit
def policy(row: np.ndarray, xs: np.ndarray) -> np.ndarray:
    w = np.maximum(row, 0.0)
    w[xs == -2] = 0.0
    if w.sum() == 0:
        w[:] = xs != -2
    return w / w.sum()


@jit
def choose(w: np.ndarray) -> int:
    u = np.random.random()
    last = 0
    for j in range(len(w)):
        if w[j] > 0:
            last = j
            u -= w[j]
            if u <= 0:
                return j
    return last


@jit
def update(reg: np.ndarray, w: np.ndarray, v: np.ndarray, xs: np.ndarray) -> float:
    ev = (w * v).sum()
    for j in range(len(xs)):
        if xs[j] != -2:
            reg[j] = max(0.0, reg[j] + v[j] - ev)
    return ev
