"""Fictional station reports for a twelve-hour rainfall bulletin."""

from random import Random


TITLE = "Wettest stations in the overnight rainfall bulletin"
DESCRIPTION = (
    "A morning bulletin lists up to twelve stations by decreasing overnight "
    "rainfall in tenths of a millimetre. Equal totals favor fewer wet "
    "quarter hours, then earlier reporting order."
)


def make(n, seed):
    rng = Random(seed)
    reports = []
    for i in range(n):
        # Nearby stations share a storm duration and typical intensity.
        region, site = divmod(i, 16)
        if site == 0:
            duration = rng.choice((0, 0, 2, 5, 9, 16, 24, 32, 44))
            intensity = rng.randint(1, 6)
        wet = max(0, min(48, duration + rng.randint(-4, 4)))
        variation = wet // 2
        # Each wet interval contributes at least one 0.2 mm increment.
        increments = max(wet, wet * intensity + rng.randint(-variation, variation))
        station = f"R{region:03d}-{site:02d}"
        reports.append((station, 2 * increments, wet))
    rng.shuffle(reports)
    return tuple(reports)


def primary(row):
    return -row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)
