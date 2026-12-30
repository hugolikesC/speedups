"""A checkpoint feed near the end of a ten-kilometre walking race."""

import random


TITLE = "Walking race checkpoint standings"
DESCRIPTION = (
    "Rank bibs by fewest checkpoints remaining, then by elapsed tenths of a "
    "second at the latest crossing, preserving feed order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    bibs = list(range(1, n + 1))
    rng.shuffle(bibs)
    reports = [[], [], [], []]
    for bib in bibs:
        # Most walkers have finished by the 100-minute snapshot.
        draw = rng.randrange(100)
        left = 0 if draw < 72 else 1 if draw < 92 else 2 if draw < 99 else 3
        report = reports[left]
        if report and rng.randrange(20) == 0:
            elapsed = report[-1][2]  # A pair crossed together.
        else:
            elapsed = rng.randrange(30000 if left == 0 else 52000, 60001)
        report.append((bib, left, elapsed))

    rows = []
    for report in reports:
        if report:
            # The first transmission from the next mat can arrive early.
            join = len(rows)
            rows.extend(report)
            if join and rng.randrange(4):
                rows[join - 1], rows[join] = rows[join], rows[join - 1]
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return max(1, n // 10)
