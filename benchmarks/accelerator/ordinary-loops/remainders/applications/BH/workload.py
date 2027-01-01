"""Sum the milliseconds that display requests wait for a sensor sample.

The display requests a reading every gap_ms starting at time zero. The
sensor produces its first sample at first_ms and then one every period_ms.
Each request uses the first sample at or after its arrival. A sample may
answer several requests, and a request exactly on a sample waits zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period_ms = rng.choice((8, 10, 12, 16, 20, 24, 25))
    first_ms = rng.randrange(period_ms)
    gap_ms = rng.randint(2, period_ms - 1)
    return n, gap_ms, first_ms, period_ms


def total(n, gap_ms, first_ms, period_ms):
    return sum((first_ms - gap_ms * i) % period_ms for i in range(n))


def check(n, gap_ms, first_ms, period_ms):
    """Advance the sensor clock until it reaches each request."""
    request = 0
    sample = first_ms
    waiting = 0
    for _ in range(n):
        while sample < request:
            sample += period_ms
        waiting += sample - request
        request += gap_ms
    return waiting
