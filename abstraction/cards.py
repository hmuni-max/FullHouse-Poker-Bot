"""Suit-invariant starting hands, empirical equity quantiles, bet translation."""

import numpy as np

from bots.base import equity, sample
from engine import STACK, State, draw, jit, limits
from settings import C

A = C["abstraction"]
F = tuple(map(float, A["fractions"]))
K = A["clusters"]
M = A["runouts"]
V = A["villains"]


@jit
def pre(x: int, y: int) -> int:
    a, b = max(x % 13, y % 13), min(x % 13, y % 13)
    return 13 * a + b if x // 13 != y // 13 else 13 * b + a


@jit
def actions(s: State) -> np.ndarray:
    """Sorted raises after fold and call. -2 denotes an absent action."""
    cost, lo = limits(s)
    high = max(s[0], s[1])
    xs = np.full(3 + len(F), -2, np.int64)
    if cost:
        xs[0] = -1
    xs[1] = 0
    if lo:
        prev = 0
        for i, f in enumerate(F):
            x = max(lo, high + int(2 * high * f + 0.5))
            if prev < x < STACK:
                xs[2 + i] = x
                prev = x
        xs[-1] = STACK
    return xs


@jit
def translate(s: State, x: int) -> int:
    if x <= 0:
        return x + 1
    xs = actions(s)
    best = STACK + 1
    result = -1
    for j in range(2, len(xs)):
        if xs[j] > 0 and abs(xs[j] - x) < best:
            best = abs(xs[j] - x)
            result = j
    return result


@jit
def feature(d: np.ndarray, p: int, r: int) -> np.ndarray:
    """Sorted conditional showdown equities on sampled final boards."""
    q = np.empty(M)
    for i in range(M):
        h = sample(d, p, r)
        q[i] = equity(h, p, 3, V)
    if r == 3:
        q[:] = q.mean()
    return np.sort(q)


@jit
def bucket(q: np.ndarray, centers: np.ndarray) -> int:
    best, idx = 1e9, 0
    for k in range(K):
        dist = 0.0
        for j in range(M):
            dist += abs(q[j] - centers[k, j])
        if dist < best:
            best, idx = dist, k
    return idx


@jit
def data(seed: int, n: int, r: int) -> np.ndarray:
    np.random.seed(seed)
    x = np.empty((n, M))
    for i in range(n):
        x[i] = feature(draw(), 0, r)
    return x


@jit
def starting(seed: int, n: int) -> np.ndarray:
    np.random.seed(seed)
    out = np.empty(169)
    for i in range(169):
        a, b = divmod(i, 13)
        d = np.zeros(9, np.int64)
        d[0], d[1] = a, b + 13 * int(a >= b)
        out[i] = equity(d, 0, 0, n)
    return out


def fit(x: np.ndarray) -> np.ndarray:
    centers = x[x.mean(1).argsort()[len(x) // (2 * K) :: len(x) // K][:K]].copy()
    for _ in range(A["iterations"]):
        ids = np.abs(x[:, None] - centers).sum(2).argmin(1)
        for i in range(K):
            if (ids == i).any():
                centers[i] = np.median(x[ids == i], axis=0)
    return centers[centers.mean(1).argsort()]


if __name__ == "__main__":
    centers = []
    for r in (1, 2, 3):
        x = data(C["seed"] + r, A["examples"], r)
        centers.append(fit(x))
        print(r, centers[-1].mean(1).round(3))
    eq = starting(C["seed"], A["pre_samples"])
    print("AA", eq[-1], "72o", eq[65])
    np.savez("cards.npz", centers=centers, eq=eq)
