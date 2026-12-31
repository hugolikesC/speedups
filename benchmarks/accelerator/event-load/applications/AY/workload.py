"""How many days did the depot have each number of fence panels on hire?"""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Return the report length and exactly n rental ledger entries."""
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    rows = []
    while len(rows) < n:
        # Day zero is Monday. Sample weeks in proportion to the number
        # of days they contribute, then choose an available dispatch day.
        monday = 7 * (draw(max(1, horizon)) // 7)
        weekdays = max(1, min(5, horizon - monday))
        kind = draw(10)
        if kind < 3:
            # Festival sites prefer Thursday or Friday delivery.
            first = 3 if weekdays >= 4 else 0
            start = monday + first + draw(weekdays - first)
            stop = min(horizon, monday + 7 + draw(2))
            rows.append((start, stop, 20 + 4 * draw(26)))
            # Additional entrance lanes are fenced only at the weekend.
            if len(rows) < n and monday + 5 < horizon and draw(3) == 0:
                rows.append((monday + 5, min(horizon, monday + 7), 4 + 2 * draw(10)))
        elif kind < 7:
            # Small works crews book short runs for local repairs.
            start = monday + draw(weekdays)
            stop = min(horizon, start + 2 + draw(6))
            rows.append((start, stop, 4 + draw(17)))
        else:
            # Building sites rent by the week. A partial collection
            # reduces the original booking only from collection onward.
            start = monday + draw(weekdays)
            weeks = 2 + draw(11)
            stop = min(horizon, start + 7 * weeks)
            panels = 4 * (8 + draw(33))
            rows.append((start, stop, panels))
            if len(rows) < n and draw(2) == 0:
                pickup = start + 7 * (1 + draw(weeks - 1))
                if pickup < stop:
                    returned = 2 * (1 + draw(panels // 4))
                    rows.append((pickup, stop, -returned))
    return horizon, tuple(rows)


def direct(horizon, events):
    """Count panel loads by day for short reports only."""
    changes = [0] * (horizon + 1)
    for start, stop, panels in events:
        changes[start] += panels
        changes[stop] -= panels
    changes.pop()  # The exclusive end is a boundary, never a rental day.
    return tuple(sorted(Counter(accumulate(changes)).items()))
