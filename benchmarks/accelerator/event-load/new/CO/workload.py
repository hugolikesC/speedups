"""Sheltered seat requests at an outdoor market during passing showers."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Group reservations and subsequent changes by forecast bulletin."""
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported reservation count or reporting interval")

    mask = (1 << 64) - 1
    state = (0 if seed is None else seed) & mask

    def draw(width):
        nonlocal state
        state = (state * 2862933555777941757 + 3037000493) & mask
        return (state * width) >> 64

    party_sizes = (1, 1, 2, 2, 2, 3, 3, 4, 4, 5, 6, 8)
    ledger = []
    while len(ledger) < n:
        onset = draw(max(horizon, 1))
        forecast = 15 + 5 * draw(10)
        reserved_to = min(horizon, ((onset + forecast + 4) // 5) * 5)
        clears = min(horizon, onset + forecast + draw(31) - 12)
        arrival_span = min(12, max(1, clears - onset))
        groups = min(n - len(ledger), 2 + draw(6) + draw(9))
        bookings = []
        for _ in range(groups):
            seats = party_sizes[draw(len(party_sizes))]
            if draw(5) < 2:
                # Advance requests start on a five-minute boundary.
                start = max(0, (onset // 5 - draw(2)) * 5)
                stop = reserved_to
            else:
                # Walk-ins arrive while it rains and book in five-minute units.
                start = onset + draw(arrival_span)
                stop = min(horizon, start + 5 * (1 + draw(5)))
            bookings.append((start, stop, seats))
        ledger.extend(bookings)

        # Amend each booking at most once. Truncating this batch at n
        # therefore never leaves a release without its original request.
        for start, stop, seats in bookings:
            if len(ledger) == n:
                break
            response = draw(12)
            if response == 0:
                ledger.append((start, stop, -seats))
            elif clears < stop and response <= 9:
                ledger.append((max(start, clears), stop, -seats))
            elif clears > stop and response <= 6:
                ledger.append((stop, clears, 1 + draw(seats)))

    return horizon, tuple(ledger)


def direct(horizon, events):
    """Tabulate demand by minute on short reporting intervals."""
    changes = [0] * (horizon + 1)
    for start, stop, seats in events:
        changes[start] += seats
        changes[stop] -= seats
    changes.pop()
    counts = Counter(accumulate(changes))
    return tuple(sorted(counts.items()))
