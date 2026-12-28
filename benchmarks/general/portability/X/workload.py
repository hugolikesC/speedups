"""Find the oldest pending photo metadata entry in each service queue."""

from random import Random


def project(row):
    _, group, tier, minimum = row
    return 5 * group + max(tier, minimum)


def special(rows, requests):
    first = {}
    for i, (_, group, tier, minimum) in enumerate(rows):
        key = 5 * group + (tier if tier >= minimum else minimum)
        first.setdefault(key, i)
    return tuple(first.get(key, -1) for key in requests)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    group_base = 1000 + draw(8000)
    photo_base = 100000 + draw(900000)
    # A mixed service plan for each block of five groups.
    tiers = []
    for _ in range(8):
        offset = draw(5)
        tiers.extend((offset + j) % 5 for j in range(5))

    rows = []
    for i in range(512):
        # Each photo belongs to its source album and one or two feeds.
        album = draw(20) if i < 448 else 30 + draw(9)
        feed = 20 + draw(10)
        minimum = 1 + draw(4) if draw(5) == 0 else 0
        photo = photo_base + i
        rows.append((photo, group_base + album, tiers[album], minimum))
        rows.append((photo, group_base + feed, tiers[feed], minimum))
        if draw(4) == 0:
            other = 20 + (feed - 20 + 1 + draw(9)) % 10
            rows.append((photo, group_base + other, tiers[other], minimum))

    # Requests come from the group roster, including an empty new album.
    ordinary = tuple(5 * (group_base + g) + tiers[g]
                     for g in (*range(30), 39))
    adverse = tuple(5 * (group_base + g) + urgency
                    for g in range(30, 40) for urgency in range(tiers[g], 5))
    catalog = tuple(rows)
    return {"ordinary": (catalog, ordinary), "adverse": (catalog, adverse)}
