"""Synthetic home temperature checks against a portable reference instrument."""

from collections import Counter
from itertools import count
from random import Random


def _visits(rng):
    """Keep room probes fixed across several heating or cooling cycles."""
    first_probe = 1
    for home in count(1):
        meter = 1 + (home - 1) // 4
        rooms = rng.randrange(2, 6)
        offsets = tuple(rng.choice((-1, 0, 0, 0, 0, 1)) for _ in range(rooms))
        for _ in range(rng.randrange(2, 6)):
            step = rng.choice((-2, -1, -1, 0, 1, 1, 2))
            for room, bias in enumerate(offsets):
                yield home, first_probe + room, meter, step, bias
        first_probe += rooms


def _tick(rng, step):
    return max(-2, min(2, step + rng.choice((-1, 0, 0, 0, 1))))


def _repeats(rng, keys, cap):
    """Limit retained records to the number of observations of each key."""
    for key, observed in Counter(keys).items():
        size = min(observed, rng.randrange(1, cap + 1))
        for revision in range(1, size + 1):
            yield key, revision


def generate(seed, n):
    """Return the five audit tables, their equality edges and the home column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected an integer n from 1 through 8192")
    rng = Random(seed)
    readings = []
    references = []
    for trial, (home, probe, meter, step, bias) in enumerate(_visits(rng), 1):
        samples = min(n - len(readings), rng.randrange(3, 7))
        for _ in range(samples):
            readings.append((_tick(rng, step + bias), home, trial, probe))
        for repeat in range(1, min(samples, rng.randrange(1, 4)) + 1):
            references.append((_tick(rng, step), meter, trial, repeat))
        if len(readings) == n:
            break

    # Installed probes come from lots of twelve. Each gain converts a tick
    # to tenths of a degree. The two instruments have separate histories.
    profiles = tuple(
        (rng.choice((1, 1, 2)), 1 + (probe - 1) // 12, revision, probe)
        for probe, revision in _repeats(rng, (row[3] for row in readings), 3)
    )
    # Each bench test carries a confidence weight and a temperature setpoint.
    bench = tuple(
        (rng.choice((0, 1, 1, 1, 2)), test, lot, rng.choice((180, 210, 240)))
        for lot, test in _repeats(rng, (row[1] for row in profiles), 3)
    )
    certificates = tuple(
        (rng.choice((1, 1, 2)), meter, revision, rng.choice((180, 210, 240)))
        for meter, revision in _repeats(rng, (row[1] for row in references), 2)
    )

    tables = (tuple(readings), tuple(references), profiles, bench, certificates)
    edges = ((0, 2, 2), (0, 3, 3), (2, 1, 2), (1, 1, 1))
    return tables, edges, 1
