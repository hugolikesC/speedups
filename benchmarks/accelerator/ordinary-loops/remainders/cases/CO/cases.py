"""Two readouts change by different signed amounts between samples.

A shortcut must preserve which readout moves first, where each wraps and
whether a stepped range reaches a cutoff. A failed sample can leave only
one counter advanced, while an empty range skips the remainder entirely.
"""


def weighted(n, period, phase, rate, load, change):
    """Sample the wrapped phase and the changing load before either moves."""
    return sum(((rate * i + phase) % period) * (load + change * i)
               for i in range(n))


def past_mark(n, period, phase, rate, load, change):
    """The load keeps changing even at skipped positions below mark three."""
    return sum(load + change * i for i in range(n)
               if (rate * i + phase) % period >= 3)


def after_step(n, period, phase, rate, load, change):
    """The phase advances before sampling, but the load changes afterward."""
    total = 0
    for i in range(n):
        phase += rate
        total += (phase % period) * load
        load += change
    return total


def separation(n, period, left, dx, right, dy):
    """Subtract the displayed positions after wrapping each one separately."""
    return sum(((left + dx * i) % period - (right + dy * i) % period) ** 2
               for i in range(n))


def window(first, stop, stride, period, cutoff):
    """Ticks can skip the threshold or traverse a cycle in reverse."""
    return sum(7 - 3 * i for i in range(first, stop, stride)
               if (4 * i - 1) % period >= cutoff)


def record(counters, first, stop, stride, period):
    """A zero divisor interrupts the update between the two writes."""
    total = 0
    for tick in range(first, stop, stride):
        counters[0] += 3
        slot = (tick + counters[0]) % period
        counters[1] -= 2
        total += slot * counters[1]
    return total


def cases():
    for n, period, x, dx, y, dy in (
        (0, 0, -7, 3, 6, -2),
        (1, 7, -1, -3, 8, 4),
        (8, 8, -17, 6, 13, -4),
        (11, 7, 6, 5, -2, -5),
        (34, 9, 2, 4, 11, -5),
        (41, 13, -19, -16, 16, 11),
        (63, -8, 4, 5, -8, 7),
        (96, 1, -3, 5, 9, -4),
        (13, 7, 3, -3, 1.5, 2),
        (4, 0, -5, 6, -8, 3),
        (509, 22, 7, -6, 18, 10),
    ):
        for fn in (weighted, past_mark, after_step, separation):
            yield fn, (n, period, x, dx, y, dy), {}

    for first, stop, stride, period, cutoff in (
        (-5, 21, 4, 10, 5),
        (-5, 21, 4, 10, 6),
        (17, -22, -3, 11, 10),
        (19, -17, -4, 8, 7),
        (-19, 14, 5, 9, 9),
        (2, 38, 3, -7, -3),
        (5, 5, 2, 0, 0),
        (-4, 8, -2, 0, -1),
        (13, 1, -3, 0, 0),
        (2, 2, 0, 0, 1),
    ):
        yield window, (first, stop, stride), {"period": period, "cutoff": cutoff}
        yield record, ([7, cutoff], first, stop, stride), {"period": period}
