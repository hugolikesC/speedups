"""Exact minutes at each headcount for the park lawn booking calendar."""


def _packed(horizon, events):
    from collections import Counter
    from itertools import accumulate

    last_day = horizon % 1440
    if 0 < last_day <= 15:
        # Only this day permits minute starts. Its bookings end at the horizon.
        cut = horizon - last_day
        slots = [0] * (cut // 15 + 1)
        tail = [0] * last_day
        for a, b, places in events:
            if a >= cut:
                tail[a - cut] += places
            else:
                slots[a // 15] += places
                slots[b // 15] -= places
        slots.pop()
        minutes = {k: 15 * v for k, v in Counter(accumulate(slots)).items()}
        for level in accumulate(tail):
            minutes[level] = minutes.get(level, 0) + 1
    else:
        # Round a clipped booking out to the next boundary. The final
        # difference removes exactly the headcount on the padded portion.
        size = (horizon + 14) // 15
        slots = [0] * (size + 1)
        for a, b, places in events:
            slots[a // 15] += places
            slots[(b + 14) // 15] -= places
        final = -slots.pop()
        minutes = {k: 15 * v for k, v in Counter(accumulate(slots)).items()}
        minutes[final] -= 15 * size - horizon
    return tuple(sorted(minutes.items()))


def _scattered(horizon, events):
    # Keep a single booking by reference. Allocate a list only on a second
    # visit to that calendar day, including amendments to the same permit.
    days = {}
    find = days.get
    for event in events:
        day = event[0] // 1440
        group = find(day)
        if group is None:
            days[day] = event
        elif type(group) is tuple:
            days[day] = [group, event]
        else:
            group.append(event)

    minutes = {}
    get = minutes.get
    for group in days.values():
        if type(group) is tuple:
            a, b, places = group
        elif len(group) == 2 and group[0][1] == group[1][1]:
            # A cancellation or guest adjustment shares the permit's end.
            (a, b, places), (c, _, extra) = group
            if c < a:
                a, c = c, a
                places, extra = extra, places
            if a < c and places:
                minutes[places] = get(places, 0) + c - a
            a, places = c, places + extra
        else:
            changes = {}
            delta = changes.get
            for a, b, places in group:
                changes[a] = delta(a, 0) + places
                changes[b] = delta(b, 0) - places
            level = previous = 0
            for time in sorted(changes):
                if level:
                    minutes[level] = get(level, 0) + time - previous
                level += changes[time]
                previous = time
            continue
        if places and a < b:
            minutes[places] = get(places, 0) + b - a

    # Days are independent. Unpriced time includes both gaps and cancellations.
    idle = horizon - sum(minutes.values())
    if idle:
        minutes[0] = idle
    return tuple(sorted(minutes.items()))


def solve(horizon, events):
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, places = events[0]
        span = b - a
        if not span or not places:
            return ((0, horizon),)
        if span == horizon:
            return ((places, span),)
        return tuple(sorted(((0, horizon - span), (places, span))))
    if horizon <= 90 * len(events):
        return _packed(horizon, events)
    return _scattered(horizon, events)
