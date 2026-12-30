"""Plan site visits for a public drinking fountain programme."""

import random


TITLE = "Site survey shortlist for new public drinking fountains"
DESCRIPTION = (
    "Select up to twelve candidate sites for a field survey. Sites with fewer "
    "public fountains within a ten-minute walk come first, with higher estimated "
    "weekly foot traffic breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Typical weekday traffic in groups of 25 and weekend traffic as a percentage.
    profiles = (
        ("park", 4, 48, 140, 225),
        ("trail entrance", 2, 20, 170, 300),
        ("transit plaza", 40, 160, 30, 80),
        ("market square", 18, 95, 120, 180),
        ("civic centre", 8, 68, 25, 75),
    )
    sites = []
    for i in range(n):
        venue, low, high, pct_low, pct_high = rng.choice(profiles)
        weekday = rng.randint(low, high)
        weekend = (weekday * rng.randint(pct_low, pct_high) + 50) // 100
        nearby = rng.choice((0, 0, 0, 1, 1, 2, 3))
        sites.append((f"PF-{i + 1:04d}", nearby, 25 * weekday, 25 * weekend, venue))
    return tuple(sites)


def primary(row):
    return row[1]


def secondary(row):
    return -(5 * row[2] + 2 * row[3])


def limit(n):
    return min(n, 12)
