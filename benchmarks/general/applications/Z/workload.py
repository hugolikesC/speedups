"""Compare scheduled and assigned seats on a network of bus departures."""

from operator import add, sub
from random import Random


_NAME = "Bus departure seat shortfalls"
_FLEET = (24, 32, 40, 48, 56, 72)
_WIDTH = 256
_ZERO = (0, 0, 0, 0, 0)


def _totals(data, offset):
    # Exclude a possible dangling last byte from the planned seats.
    planned = data[offset:-1:2]
    actual = data[offset + 1::2]
    cancelled = reduced = missing = 0
    for need, have in zip(planned, actual):
        if have < need:
            missing += need - have
            if have:
                reduced += 1
            else:
                cancelled += 1
    return sum(planned), sum(actual), cancelled, reduced, missing


def scan(data):
    """Length, first and last byte, then complete pairs at both alignments."""
    if not data:
        return 0, None, None, _ZERO, _ZERO
    return len(data), data[0], data[-1], _totals(data, 0), _totals(data, 1)


def merge(a, b):
    """Combine neighboring fragments, including the pair across the cut."""
    if not a[0]:
        return b
    if not b[0]:
        return a
    n, first, need, even, odd = a
    m, have, last, right_even, right_odd = b
    bridge = (need, have, int(need > 0 and have == 0),
              int(0 < have < need), max(0, need - have))
    if n % 2:
        even = tuple(map(add, even, bridge))
        right_even, right_odd = right_odd, right_even
    else:
        odd = tuple(map(add, odd, bridge))
    return (n + m, first, last, tuple(map(add, even, right_even)),
            tuple(map(add, odd, right_odd)))


class _Board:
    """Attribute each adjacent pair to the window containing its first byte."""

    __slots__ = ("_windows", "_total")

    def __init__(self):
        self._windows = []
        self._total = _ZERO + _ZERO

    def apply(self, data):
        windows = self._windows
        total = self._total
        starts = range(0, len(data) - 1, _WIDTH)
        for i, start in enumerate(starts):
            # One byte of overlap completes the last pair of this window.
            block = data[start:start + _WIDTH + 1]
            if i < len(windows):
                old, counts = windows[i]
                if old == block:
                    continue
                total = tuple(map(sub, total, counts))
            counts = _totals(block, 0) + _totals(block, 1)
            total = tuple(map(add, total, counts))
            if i == len(windows):
                windows.append((block, counts))
            else:
                windows[i] = block, counts
        while len(windows) > len(starts):
            total = tuple(map(sub, total, windows.pop()[1]))
        self._total = total
        if not data:
            return 0, None, None, _ZERO, _ZERO
        return len(data), data[0], data[-1], total[:5], total[5:]


def special():
    return _Board()


def _timetable(draw):
    plan = bytearray()
    for _ in range(80):
        base = draw(len(_FLEET) - 1)
        runs = 48 + draw(41)
        for run in range(runs):
            peak = runs // 6 <= run < runs // 3 or 2 * runs // 3 <= run < 5 * runs // 6
            planned = _FLEET[base + peak]
            allocation = draw(100)
            if allocation < 2:
                assigned = 0
            elif allocation < 14:
                assigned = _FLEET[draw(len(_FLEET))]
            else:
                assigned = planned
            plan.extend((planned, assigned))
    return plan


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    refreshes = (10 + draw(4), 23 + draw(5))
    plan = _timetable(draw)
    snapshots = [bytes(plan)]
    for poll in range(1, 36):
        if poll in refreshes:
            plan = _timetable(draw)
        else:
            run = draw(len(plan) // 2)
            pos = 2 * run + 1
            action = draw(5)
            if action < 2:
                # Swap bus assignments, sometimes between equal-sized buses.
                other = 2 * draw(len(plan) // 2) + 1
                plan[pos], plan[other] = plan[other], plan[pos]
            elif action == 2:
                plan[pos] = 0 if plan[pos] else plan[pos - 1]
            else:
                # A replacement bus covers a short sequence of departures.
                seats = _FLEET[draw(len(_FLEET))]
                stop = min(len(plan), pos + 2 * (1 + draw(6)))
                for j in range(pos, stop, 2):
                    plan[j] = seats
        snapshots.append(bytes(plan))
    return {_NAME: tuple(snapshots)}
