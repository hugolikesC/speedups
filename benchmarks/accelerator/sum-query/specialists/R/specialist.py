"""Exact weighted contribution for three independent monthly meal choices."""

from operator import itemgetter


def solve(data):
    tables = data["entrees"], data["sides"], data["drinks"]
    if not all(tables):
        return 0

    # Start with one empty bundle and charge its monthly discount once.
    mass, balance = 1, -300
    for rows in tables:
        if not mass:
            # Signed votes can cancel even though the weighted margin survives.
            if not balance:
                return 0
            balance *= sum(map(itemgetter(3), rows))
            continue

        votes = margin = 0
        for price, food, labor, weight in rows:
            votes += weight
            margin += (20 * price - food - labor) * weight
        balance = balance * votes + mass * margin
        mass *= votes
    return balance
