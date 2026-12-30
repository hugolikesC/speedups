import random


TITLE = "Road repair inspections by district and open defects"
DESCRIPTION = (
    "Inspection tickets arrive nearly grouped by district and sort by increasing "
    "district number, then by decreasing total open defects across six road "
    "sections, keeping arrival order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    tickets = list(range(1, n + 1))
    rng.shuffle(tickets)
    rows = []
    boundaries = []
    district = 1
    while tickets:
        remaining = len(tickets)
        size = remaining if remaining < 32 else rng.randint(16, min(64, remaining - 16))
        if rows:
            boundaries.append(len(rows))
        for _ in range(size):
            counts = tuple(rng.choice((0, 0, 0, 1, 1, 2, 3)) for _ in range(6))
            rows.append((district, tickets.pop(), counts))
        district += 1

    # A few neighboring reports cross district boundaries during the merge.
    for i in rng.sample(boundaries, (len(boundaries) + 1) // 2):
        rows[i - 1], rows[i] = rows[i], rows[i - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -sum(row[2])


def limit(n):
    return min(n, 64)
