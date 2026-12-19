import time

import numpy as np

from engine import jit, rank


@jit
def bench(ds):
    total = 0
    for i in range(len(ds)):
        total += rank(ds[i], 0)
    return total


if __name__ == "__main__":
    ds = np.random.default_rng(42).random((500000, 52)).argsort()[:, :9].copy()
    bench(ds[:1])
    t = time.perf_counter()
    for _ in range(4):
        bench(ds)
    print("Meval/s", 2 / (time.perf_counter() - t))
