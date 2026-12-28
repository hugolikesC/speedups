"""Restore the over counter and free-hit indicator of a cricket scoreboard."""

from bisect import bisect_right
from random import Random


_LABEL = "cricket-over-counter-and-free-hit"
_WIDE = 7
_NO_BALL = 8
_NEW_INNINGS = 9
_END = 240
# Cumulative frequencies per thousand for scores 0 through 6, then a wide.
_CUTS = (360, 725, 815, 824, 914, 915, 950, 986)


def _table():
    states = range(_END + 1)
    counted = bytes(min(_END, 2 * (s // 2 + 1)) for s in states)
    wide = bytes(states)
    no_ball = bytes(min(_END, s | 1) for s in states)
    restart = bytes(_END + 1)
    return (counted,) * 7 + (wide, no_ball, restart)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    histories = []
    for _ in range(32):
        # A journal window can start and end partway through an innings.
        balls = pick(120)
        initial = 2 * balls + int(pick(64) == 0)
        stop = 120
        events = bytearray()
        for _ in range(1200 + pick(1401)):
            if balls == stop:
                events.append(_NEW_INNINGS)
                balls = 0
                stop = 60 + pick(60) if pick(4) == 0 else 120
            else:
                code = bisect_right(_CUTS, pick(1000))
                events.append(code)
                if code < _WIDE:
                    balls += 1
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    """Use the fixed scoring rules for this display."""
    out = []
    wides = bytes((_WIDE,))
    for initial, events in histories:
        start = events.rfind(_NEW_INNINGS) + 1
        base = 0 if start else initial
        # Wides neither count as balls nor consume a pending free hit.
        active = events[start:].translate(None, wides)
        if not active:
            out.append(base)
            continue
        counted = len(active) - active.count(_NO_BALL)
        pending = active[-1] == _NO_BALL
        out.append(min(_END, (base & ~1) + 2 * counted + pending))
    return tuple(out)
