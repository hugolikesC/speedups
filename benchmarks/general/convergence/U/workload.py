"""Replay five-minute mode samples for a rechargeable reading lamp."""

from random import Random


_FULL = 120
_CHANGES = (0, -1, -2, 3, 5)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(min(_FULL, max(0, s + d)) for s in range(_FULL + 1))
                  for d in _CHANGES)
    histories = []
    for _ in range(32):
        initial = pick(_FULL + 1)
        offset = pick(288)
        length = 6 * 288 + pick(2 * 288)
        days = (offset + length + 287) // 288
        samples = bytearray((days + 1) * 288)
        next_charge = pick(3)
        for day in range(days):
            base = day * 288
            if pick(3):
                start = base + 72 + pick(19)
                count = 3 + pick(10)
                samples[start:start + count] = bytes([1 + pick(2)]) * count

            start = base + 210 + pick(25)
            count = 6 + pick(25)
            samples[start:start + count] = bytes([1 + pick(2)]) * count

            if day == next_charge:
                start = base + 264 + pick(12)
                count = 12 + pick(73)
                samples[start:start + count] = bytes([3 + pick(2)]) * count
                next_charge += 2 + pick(3)
        histories.append((initial, bytes(samples[offset:offset + length])))
    return {"Rechargeable reading lamp display": (table, tuple(histories))}


def _finish(initial, active, changes, full):
    # Total and extrema of the suffix sums, including the empty suffix.
    total = high = low = 0
    for code in reversed(active):
        total += changes[code]
        if total > high:
            if total >= full + low:
                return full + low
            high = total
        elif total < low:
            if total <= high - full:
                return high
            low = total
    return min(full + low, max(high, initial + total))


def special(label, table, histories):
    full = len(table[0]) - 1
    # For a clipped addition, the two endpoint images recover its increment.
    changes = tuple(row[0] + row[-1] - full for row in table)
    idle = bytes(i for i, change in enumerate(changes) if change == 0)
    return tuple(_finish(initial, events.translate(None, idle), changes, full)
                 for initial, events in histories)
