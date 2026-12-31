"""Busy time by engine count for the three print banks."""

from collections import defaultdict
from operator import itemgetter


def solve(horizon, events):
    if not horizon:
        return ()

    # Each bank's nonempty jobs are already ordered by both endpoints.
    starts = [job for job in events if job[0] != job[1]]
    if not starts:
        return ((0, horizon),)
    # The final start flushes all real stops. Its stop is never consumed.
    starts.append((horizon, horizon + 1, 0))
    finishing = iter(sorted(starts, key=itemgetter(1)))
    starts.sort(key=itemgetter(0))
    _, end, leaving = next(finishing)
    durations = [0] * 8
    previous = busy = 0
    for start, _, entering in starts:
        while end <= start:
            durations[busy] += end - previous
            busy -= leaving
            previous = end
            _, end, leaving = next(finishing)
        durations[busy] += start - previous
        busy += entering
        previous = start
        # Positive jobs can raise the load only at a start. Switch before
        # a signed job or an extra bank can invalidate the eight slots.
        if (entering < 0 or busy > 7) and type(durations) is list:
            durations = defaultdict(int, enumerate(durations))
    if type(durations) is not list:
        return tuple(sorted((k, t) for k, t in durations.items() if t))
    return tuple((count, ticks) for count, ticks in enumerate(durations) if ticks)
