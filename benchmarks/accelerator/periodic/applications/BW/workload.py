"""A five-slot capture ring with replay and archival read meters."""

from itertools import cycle, islice
from random import Random


def _step(incoming, short_reads, full_reads):
    # All clients read the sealed buffers before the oldest slot is reused.
    recent = short_reads + full_reads
    return (
        (0, 0, 0, 0, 0, 0, 0, incoming),
        (1, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0),
        (recent, recent, full_reads, full_reads, full_reads, 1, 0, 0),
        (0, 0, 0, 0, 1, 0, 1, 0),
    )


def generate(seed, ticks):
    rng = Random(seed)
    period = rng.choice((4, 6, 8))
    unit = rng.randint(512, 8192)
    buffers = tuple(rng.randint(unit, 4 * unit) for _ in range(5))
    state = buffers + (rng.randint(0, 1_000_000), rng.randint(0, 1_000_000))
    steps = []
    for phase in range(period):
        chunk = rng.randint(unit, 2 * unit)
        if phase < period // 2:
            steps.append(_step(2 * chunk, rng.randint(3, 6), 1))
        else:
            steps.append(_step(chunk, rng.randint(1, 2), 2))
    return state, tuple(steps), ticks


def direct(state, schedule, ticks):
    if ticks == 0:
        return state
    a, b, c, d, e, replay, archive = state
    phases = ((step[0][-1], step[5][0], step[5][2]) for step in schedule)
    for incoming, recent, full in islice(cycle(phases), ticks):
        replay += recent * (a + b) + full * (c + d + e)
        archive += e
        a, b, c, d, e = incoming, a, b, c, d
    return a, b, c, d, e, replay, archive
