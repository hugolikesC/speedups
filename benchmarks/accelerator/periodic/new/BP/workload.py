"""Track edit boundaries and completed footage on a looping news stream."""

from itertools import cycle
from random import Random


def _append(length, overlap):
    return (
        (0, 0, 1, 0, 0, -overlap),
        (0, 0, 1, 0, 0, 0),
        (0, 0, 1, 0, 0, length - overlap),
        (-1, 0, 1, 1, 0, 0),
        (0, -1, 1, 0, 1, -overlap),
    )


def generate(seed, ticks):
    """Begin after a countdown has dissolved into the opening title."""
    bits = Random(0 if seed is None else seed).getrandbits
    countdown = 30 * (5 + bits(2))
    start = countdown - (6 + bits(3))
    title = 30 * (4 + bits(2))
    state = (start, countdown, start + title, countdown, start)

    # One to four reports, a weather forecast and a hard cut to station ID.
    reports = [_append(30 * (20 + bits(5)) + bits(4), 6 + bits(4))
               for _ in range(1 + bits(2))]
    forecast = _append(30 * (12 + bits(4)), 9 + bits(4))
    station_id = _append(30 * (3 + bits(2)), 0)
    return state, (*reports, forecast, station_id), ticks


def direct(state, schedule, ticks):
    """Finish the outgoing clip before installing the incoming timeline."""
    start, clear, elapsed, footage, clean = state
    phases = cycle(schedule)
    for _ in range(ticks):
        step = next(phases)
        incoming = elapsed + step[0][5]
        footage += elapsed - start
        clean += incoming - clear
        start, clear, elapsed = incoming, elapsed, elapsed + step[2][5]
    return start, clear, elapsed, footage, clean
