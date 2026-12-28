"""Peak parcel queues over alternative packing windows."""

from random import Random


def label():
    return ("Packing shifts ending at scheduled truck departures",
            "Rolling parcel queue audits with changing lookback periods")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    records = []
    shifts = []
    audits = []
    for _ in range(2):
        opening = len(records)
        releases = (8 + pick(5), 29 + pick(7), 52 + pick(6))
        break_start = 31 + pick(8)
        departures = [hour * 6 + pick(3) - 1 for hour in (2, 4, 6, 8, 10)]
        departures.append(72)

        for tick in range(72):
            orders = 11 + pick(9)
            if any(start <= tick < start + 3 for start in releases):
                orders += 7 + pick(8)
            packers = 4 if 18 <= tick < 60 else 3
            if break_start <= tick < break_start + 3:
                packers -= 1
            records.append(orders - 5 * packers)

            # Matrix of candidate openings by departure. Departure is exclusive.
            for end in departures:
                if tick < end <= tick + 48:
                    shifts.append((opening + tick, opening + end - 1, None))

            # At each close, audit the current service window within this day.
            width = (3, 6, 9, 12)[pick(4)]
            first = max(0, tick + 1 - width)
            audits.append((opening + first, opening + tick, None))

    data = tuple(records)
    return {"ordinary": ("peak", data, tuple(shifts)),
            "adverse": ("peak", data, tuple(audits))}


def special(payload):
    """Share backward scans by deadline, then scatter to original positions."""
    kind, data, requests = payload
    if kind != "peak":
        raise ValueError(kind)
    groups = {}
    for position, (lo, hi, _) in enumerate(requests):
        groups.setdefault(hi, []).append((lo, position))

    out = [0] * len(requests)
    for hi, group in groups.items():
        if len(group) == 1:
            lo, position = group[0]
            waiting = peak = 0
            for excess in data[lo:hi + 1]:
                waiting += excess
                if waiting < 0:
                    waiting = 0
                elif waiting > peak:
                    peak = waiting
            out[position] = peak
            continue

        earliest = min(group)[0]
        best_from_here = peak = 0
        peaks = []
        for excess in reversed(data[earliest:hi + 1]):
            best_from_here += excess
            if best_from_here < 0:
                best_from_here = 0
            elif best_from_here > peak:
                peak = best_from_here
            peaks.append(peak)
        for lo, position in group:
            out[position] = peaks[hi - lo]
    return tuple(out)
