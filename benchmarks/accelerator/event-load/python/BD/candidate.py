"""Exact durations for integer loads over a half-open timeline."""

from sys import hash_info


def _ordered(horizon, events):
    """Avoid integer-key tables on interpreters with a small hash modulus."""
    edges = []
    for a, b, w in events:
        if w and a != b:
            edges.append((a, w))
            edges.append((b, -w))
    edges.sort()
    spans = []
    last = load = 0
    for t, delta in edges:
        if t != last:
            spans.append((load, t - last))
            last = t
        load += delta
    if last < horizon:
        spans.append((load, horizon - last))
    spans.sort()
    result = []
    for level, duration in spans:
        if result and result[-1][0] == level:
            result[-1] = (level, result[-1][1] + duration)
        else:
            result.append((level, duration))
    return tuple(result)


def solve(horizon, events):
    """Return the duration at each observed load in increasing load order."""
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, w = events[0]
        width = b - a
        if not w or not width:
            return ((0, horizon),)
        if width == horizon:
            return ((w, width),)
        idle = (0, horizon - width)
        active = (w, width)
        return (idle, active) if w > 0 else (active, idle)

    if horizon >= hash_info.modulus or n * 1000000 >= hash_info.modulus:
        return _ordered(horizon, events)

    limit = 4 * n
    last = load = 0
    end = horizon
    if horizon <= limit:
        delta = [0] * (horizon + 1)
        for a, b, w in events:
            delta[a] += w
            delta[b] -= w
        points = range(horizon + 1)
    else:
        # Only interior endpoints constrain the window. A job covering
        # the whole horizon changes the initial load but adds no endpoints.
        lo, hi = horizon, 0
        for a, b, w in events:
            if not w or a == b:
                continue
            if not a:
                load += w
                if b == horizon:
                    continue
                a = b
            elif b == horizon:
                b = a
            if a < lo:
                lo = a
            if b > hi:
                hi = b
            if hi - lo > limit:
                break

        if hi < lo:
            return ((load, horizon),)
        if hi - lo <= limit:
            # Translate lo to zero, including the two outer spans in the
            # sweep by moving its start and end into the same coordinates.
            delta = [0] * (hi - lo + 1)
            for a, b, w in events:
                if w and a != b:
                    if a:
                        delta[a - lo] += w
                    if b != horizon:
                        delta[b - lo] -= w
            points = range(len(delta))
            last = -lo
            end -= lo
        else:
            # The probe stopped early. Rebuild from all original endpoints.
            load = 0
            delta = {}
            get = delta.get
            for a, b, w in events:
                if w and a != b:
                    delta[a] = get(a, 0) + w
                    delta[b] = get(b, 0) - w
            points = sorted(delta)

    durations = {}
    get_duration = durations.get
    for t in points:
        change = delta[t]
        if change:
            if t != last:
                durations[load] = get_duration(load, 0) + (t - last)
            load += change
            last = t
    if last < end:
        durations[load] = get_duration(load, 0) + (end - last)
    return tuple(sorted(durations.items()))
