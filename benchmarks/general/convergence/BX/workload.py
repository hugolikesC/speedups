"""Replay an integer ambient-light filter for a portable display."""

from random import Random


_LABEL = "Portable display brightness from irregular ambient light samples"


def _table():
    rows = []
    for code in range(256):
        ticks = (code >> 6) + 1
        target = ((code & 63) * 255 + 31) // 63
        scale = 1 << ticks
        bias = (scale - 1) * target + scale // 2
        rows.append(bytes((state + bias) >> ticks for state in range(256)))
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Sample the interior by strata and also test both ends of the dimmer.
    starts = [0, 1, 254, 255]
    starts.extend(base + pick(4) for base in range(4, 252, 4))
    for i in range(len(starts) - 1, 0, -1):
        j = pick(i + 1)
        starts[i], starts[j] = starts[j], starts[i]

    histories = []
    for start in starts:
        ambient = pick(64)
        idle = bool(pick(2))
        events = bytearray()
        for _ in range(512 + pick(1537)):
            if pick(40) == 0:
                idle = not idle
            if pick(32) == 0:
                ambient = pick(64)
            # Jitter by one sensor step in either direction, clipped at the rails.
            noise = pick(8)
            sample = min(63, max(0, ambient + (noise == 0) - (noise == 1)))
            ticks = 2 + pick(3) if idle else 1 + (pick(6) == 0)
            events.append(((ticks - 1) << 6) | sample)
        histories.append((start, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def _final(table, initial, events):
    # Every transition preserves order. Equality at the extremes certifies
    # independence from the entire prefix, even with per-sample rounding.
    for width in (8, 32):
        if len(events) <= 2 * width:
            break
        low, high = 0, 255
        for code in events[-width:]:
            step = table[code]
            low, high = step[low], step[high]
        if low == high:
            return low

    state = initial
    for code in events:
        state = table[code][state]
    return state


def special(label, table, histories):
    return tuple(_final(table, start, events) for start, events in histories)
