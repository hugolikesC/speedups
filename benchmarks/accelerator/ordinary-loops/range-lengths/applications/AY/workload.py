"""Sum signed pulse times from a recorder read newest first.

Each one-nanosecond bin holds the same number of pulses. Its label is
the offset in nanoseconds from a trigger, with negative labels before
the trigger. The result in pulse-nanoseconds is the numerator of the
mean pulse offset. An empty recording contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(-9, 9)
    rate = rng.randint(1, 9)
    return base, n, rate


def total(base, span, rate, /):
    moment = 0
    for label in range(base, base - span, -1):
        moment += label * rate
    return moment


def check(base, span, rate, /):
    # Pair the sequence with its reversal. Each pair has the same sum
    # as the first and last labels, and each pulse is counted twice.
    return rate * span * (2 * base - span + 1) // 2
