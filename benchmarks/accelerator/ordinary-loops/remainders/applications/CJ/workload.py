"""Energy used by a timer-controlled cooling fan in an equipment cabinet.

The log covers n whole minutes. The signed offset measures minutes from a
timer reset to the start of the log. Each cycle powers the fan from minute
zero through last_on inclusive. The controller draws standby power for the
rest of the cycle. Both power settings are in watts and the total is joules.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period = rng.choice((6, 8, 10, 12))
    offset = rng.randint(1 - period, period - 1)
    on_minutes = period // 2 + rng.randint(-1, 1)
    running_watts = rng.randrange(60, 241, 10)
    standby_watts = rng.randint(1, 6)
    return n, offset, period, on_minutes - 1, running_watts, standby_watts


def total(n, offset, period, last_on, running_watts, standby_watts):
    return sum(
        60 * running_watts
        if (minute + offset) % period <= last_on
        else 60 * standby_watts
        for minute in range(n)
    )


def check(n, offset, period, last_on, running_watts, standby_watts):
    """Intersect each fan-on interval with the log and add its extra energy."""
    first_reset = (offset // period) * period - offset
    active = 0
    for reset in range(first_reset, n, period):
        start = max(0, reset)
        stop = min(n, reset + last_on + 1)
        active += max(0, stop - start)
    return 60 * (standby_watts * n + (running_watts - standby_watts) * active)
