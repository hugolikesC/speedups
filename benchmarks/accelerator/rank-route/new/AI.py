from random import Random


TITLE = "Velodrome pursuit quartet by pace and lap consistency"
DESCRIPTION = (
    "A coach picks four riders whose four flying laps on a 250 m track "
    "come closest to 80 seconds in total. Ties favor a smaller gap between "
    "the fastest and slowest laps, then registration order."
)


def make(n, seed):
    rng = Random(seed)
    riders = []
    for bib in range(1, n + 1):
        # Lap times and both timing summaries use tenths of a second.
        pace = 200 + rng.randint(-16, 16) + rng.randint(-16, 16)
        variation = rng.randint(1, 7)
        laps = tuple(pace + rng.randint(-variation, variation) for _ in range(4))
        riders.append((f"R{bib:04d}", sum(laps), max(laps) - min(laps)))
    return tuple(riders)


def primary(row):
    return abs(row[1] - 800)


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 4)
