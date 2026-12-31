"""Duration of each change in available visitor quay frontage."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Create a seasonal ledger in booking order for a shared visitor quay."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (state * 2862933555777941757 + 3037000493) & mask
        return state * bound >> 64

    days = max(1, (n + 15) // 16)
    season = days * 1440
    events = []

    def tick(minute):
        # Round every boundary identically, including adjacent reservations.
        return min(season, minute) * horizon // season

    while len(events) < n:
        day = 1440 * draw(days)
        arrival = day + (540, 780, 960)[draw(3)]
        if draw(3) == 0:
            release = day + 1440 + 480 + 15 * draw(9)
        else:
            release = arrival + 120 + 30 * draw(9)

        # A visiting club reserves one stretch per boat. Some check in
        # together, while others arrive in nearby quarter-hour slots.
        boats = 3 + draw(7)
        if draw(6) == 0:
            boats += 8 + draw(6)
        for _ in range(boats):
            if len(events) == n:
                break
            start = tick(arrival + (0 if draw(2) else 15 * (draw(7) - 3)))
            end = tick(release + 15 * (draw(5) - 2))
            hull = 55 + draw(46) + draw(56)
            space = hull + 10
            events.append((start, end, -space))
            if len(events) < n and draw(14) == 0:
                # A cancelled reservation releases exactly the same frontage.
                events.append((start, end, space))

        if len(events) < n and (boats >= 8 or draw(3) == 0):
            # The adjoining club lends a section for the visit.
            events.append((tick(arrival - 60), tick(release + 60), 200 + 100 * draw(5)))
        if len(events) < n and draw(5) == 0:
            # Morning deck work takes a short run of quay out of service.
            events.append((tick(day + 420), tick(day + 690), -50 * (1 + draw(5))))

    return horizon, tuple(events)


def direct(horizon, events):
    """Build one signed change per reporting tick for a short report."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    changes = [0] * (horizon + 1)
    for start, end, frontage in events:
        changes[start] += frontage
        changes[end] -= frontage
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
