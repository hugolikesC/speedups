"""Evaluate independent settings in increasing order, then restore caller order."""

from bisect import bisect_right
from itertools import accumulate


def _wrap(advances, widths, order, out):
    prefix = tuple(accumulate(advances, initial=0))
    n = len(advances)
    ceiling = widths[order[-1]] + 1
    change = 0
    for slot in order:
        width = widths[slot]
        if width >= change:
            change = ceiling
            ends = []
            start = 0
            while start < n:
                base = prefix[start]
                # Force a single oversized token onto its own line.
                end = bisect_right(prefix, base + width, start + 2) - 1
                ends.append(end)
                if end < n:
                    # The first excluded token sets the next possible change.
                    required = prefix[end + 1] - base
                    if required < change:
                        change = required
                start = end
            answer = tuple(ends)
        out[slot] = answer


def _admit(rows, delays, order, out):
    low = delays[order[0]]
    jobs = tuple((i, duration, due - duration)
                 for i, (duration, due) in enumerate(rows)
                 if due - duration >= low)
    first, count = 0, len(jobs)
    limit = -1
    for rank, slot in enumerate(order):
        delay = delays[slot]
        if delay > limit:
            # Jobs that expire even in an empty queue can never return.
            while first < count and jobs[first][2] < delay:
                first += 1
            if first == count:
                answer = ()
                limit = delays[order[-1]]
            else:
                i, duration, latest = jobs[first]
                accepted = [(i, duration)]
                now = delay + duration
                if rank + 1 == len(order) or delays[order[rank + 1]] > latest:
                    # The next delay already loses the first accepted job.
                    # No remaining slack measurements can enable reuse.
                    for i, duration, last in jobs[first + 1:]:
                        if now <= last:
                            now += duration
                            accepted.append((i, now - delay))
                    limit = delay
                else:
                    slack = latest - delay
                    for i, duration, last in jobs[first + 1:]:
                        if now <= last:
                            room = last - now
                            if room < slack:
                                slack = room
                            now += duration
                            accepted.append((i, now - delay))
                    limit = delay + slack
                answer = tuple(accepted)
        out[slot] = answer


def _route(points, radii, order, out):
    interior = points[1:-1]
    cap = radii[order[-1]] ** 2
    limit = -1
    for slot in order:
        radius = radii[slot]
        squared = radius * radius
        if squared > limit:
            limit = cap
            x, y = points[0]
            path = [points[0]]
            for point in interior:
                dx, dy = point[0] - x, point[1] - y
                distance = dx * dx + dy * dy
                if distance >= squared:
                    if distance < limit:
                        limit = distance
                    path.append(point)
                    x, y = point
            path.append(points[-1])
            answer = tuple(path)
        out[slot] = answer


def competitor(payload):
    operation, data, settings = payload
    if not settings:
        return ()
    if operation == "route" and len(data) <= 2:
        return (data,) * len(settings)
    order = sorted(range(len(settings)), key=settings.__getitem__)
    out = [None] * len(settings)
    if operation == "wrap":
        _wrap(data, settings, order, out)
    elif operation == "admit":
        _admit(data, settings, order, out)
    elif operation == "route":
        _route(data, settings, order, out)
    else:
        raise ValueError("unknown operation")
    return tuple(out)
