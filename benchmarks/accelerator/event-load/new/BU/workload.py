"""Count the performers playing simultaneously across craft market pitches."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    if any(type(v) is not int for v in (seed, n, horizon)):
        raise TypeError("integer settings required")
    if not 0 <= n <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("unsupported schedule size")

    rng = Random(seed)
    groups = (1, 1, 1, 1, 2, 2, 3, 4)
    if horizon == 0:
        return 0, tuple((0, 0, rng.choice(groups)) for _ in range(n))

    day = 96
    days = (horizon + day - 1) // day
    log = []
    while len(log) < n:
        # The market receives one rota from a cluster of nearby pitches.
        opening = day * rng.randrange(days)
        close = min(horizon, opening + day)
        available = close - opening
        grid = 3 if available >= 6 else 1
        first = opening + grid * rng.randrange((available + grid - 1) // grid)
        pitches = rng.choice((1, 2, 2, 3, 4))
        rounds = rng.randint(2, 5)
        revisions = []
        for pitch in range(pitches):
            # Half-hour changeovers. Alternate pitches start five minutes later.
            for turn in range(rounds):
                start = first + pitch % 2 + turn * 6
                if start >= close or len(log) + len(revisions) == n:
                    break
                stop = min(close, start + rng.choice((4, 5, 5, 6)))
                players = rng.choice(groups)
                log.append((start, stop, players))
                if len(log) + len(revisions) == n:
                    break

                change = rng.randrange(20)
                if change == 0:
                    revisions.append((start, stop, -players))
                elif change < 4:
                    # One performer misses the opening five or ten minutes.
                    revisions.append((start, min(stop, start + rng.randint(1, 2)), -1))
                elif change < 6:
                    # A guest joins just for the closing number.
                    revisions.append((max(start, stop - 2), stop, 1))
        log.extend(revisions)
    return horizon, tuple(log)


def direct(horizon, events):
    """Dense headcount histogram for short schedules."""
    differences = [0] * (horizon + 1)
    for start, stop, players in events:
        differences[start] += players
        differences[stop] -= players
    differences.pop()
    counts = Counter(accumulate(differences))
    return tuple(sorted(counts.items()))
