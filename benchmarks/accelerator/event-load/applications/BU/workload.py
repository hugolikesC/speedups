"""Occupancy of reusable storage bins in quarter-hour collection slots."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    # The ledger opens at 16:00. Choose an active night for each van
    # manifest without stepping through any intervening dates.
    nights = max(1, (horizon + 95) // 96)
    events = []
    while len(events) < n:
        evening = 96 * draw(nights)
        slots = max(1, min(24, horizon - evening))
        wave = (draw(slots) + draw(slots)) // 2
        dispatch = evening + 56 + 2 * draw(10)
        bookings = min(n - len(events), 3 + draw(9))
        adjustments = []
        for _ in range(bookings):
            start = evening + min(slots - 1, max(0, wave + draw(5) - 2))
            pickup = dispatch + (96 if draw(12) == 0 else 0)
            end = min(horizon, pickup)
            size = draw(20)
            if size < 15:
                bins = 1 + draw(3)
            elif size < 19:
                bins = 4 + draw(5)
            else:
                bins = 9 + draw(16)
            events.append((start, end, bins))

            change = draw(20)
            if change == 0:
                adjustments.append((start, end, -bins))
            elif change < 4:
                early = pickup - 1 - draw(8)
                if early < end:
                    adjustments.append((early, end, -1 - draw(bins)))

        # Amendments follow their bookings in the same manifest. The
        # requested prefix of the ledger can end before a correction.
        events.extend(adjustments[:n - len(events)])
    return horizon, tuple(events)


def direct(horizon, events):
    """Dense control for short observation windows."""
    changes = [0] * (horizon + 1)
    for start, end, bins in events:
        changes[start] += bins
        changes[end] -= bins
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
