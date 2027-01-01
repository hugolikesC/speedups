"""Correct the sum of sampled pulse times in a simulated recorder.

The clock starts a few picoseconds behind and loses a fixed number of
picoseconds per tick. The recorder samples every second or third tick.
A batch needs the sum of all corrections in picoseconds before computing
its mean pulse time. Tick indices count from calibration, so moving the
batch later adds drift even when its length and sampling interval stay fixed.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(1, 4)
    stride = rng.randint(2, 3)
    offset = rng.randint(1, 5)
    drift = rng.randint(1, 5)
    if distant:
        first += 10**10
    stop = first + stride * n
    return first, stop, stride, offset, drift


def total(first, stop, stride, offset, drift):
    correction = 0
    for tick in range(first, stop, stride):
        correction += offset + drift * tick
    return correction


def check(first, stop, stride, offset, drift):
    # Each correction exceeds its predecessor by stride * drift. The
    # batch contains 0 + 1 + ... + (count - 1) of those increments.
    count = len(range(first, stop, stride))
    base = offset + first * drift
    increments = count * (count - 1) // 2
    return count * base + increments * stride * drift
