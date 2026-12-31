"""Concurrent seat requests on a community bus network."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    state = (seed * 747796405 + 2891336453) & 0xffffffff

    def pick(count):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * count) >> 32

    def timetable(first, last, legs):
        # Five-minute dispatch slots after 06:00, with a shared bus delay.
        seconds = (first + pick(last-first+1)) * 300 + pick(150)
        stops = [(seconds*horizon + 28800) // 57600]
        for _ in range(legs):
            seconds += 180 + pick(301)
            stops.append((seconds*horizon + 28800) // 57600)
        return stops

    # Outbound and return windows for work, market and evening classes.
    windows = ((3, 23, 114, 133), (48, 66, 82, 96), (108, 126, 145, 170))
    sizes = (1, 1, 1, 1, 1, 1, 2, 2, 2, 3, 4)
    events = []
    while len(events) < n:
        kind = pick(10)
        out_lo, out_hi, back_lo, back_hi = windows[kind // 4]
        legs = 5 + pick(5)
        outward = timetable(out_lo, out_hi, legs)
        home = timetable(back_lo, back_hi, legs)

        for _ in range(4 + pick(7)):
            board = pick(legs)
            leave = legs if pick(4) else board + 1 + pick(legs-board)
            size = sizes[pick(len(sizes))]
            events.append((outward[board], outward[leave], size))

            # A later amendment removes some or all passengers from this
            # booking. Only the remaining passengers can request a return.
            if pick(16) == 0:
                removed = 1 + pick(size)
                events.append((outward[board], outward[leave], -removed))
                size -= removed
            if size and pick(5):
                events.append((home[legs-leave], home[legs-board], size))
            if len(events) >= n:
                break

    # A booking log can end before a correction or return is recorded.
    del events[n:]
    return horizon, tuple(events)


def direct(horizon, events):
    changes = [0] * (horizon + 1)
    for start, end, seats in events:
        changes[start] += seats
        changes[end] -= seats
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
