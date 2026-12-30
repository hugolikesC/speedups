from collections import defaultdict
from heapq import nsmallest


TITLE = "Tea offers grouped by base with shared case weights"
IDEA = (
    "Group offers by tea base in input order and price only the groups needed "
    "for the requested prefix, sharing case weight and rounding offset across "
    "matching pack counts and sizes. The lookup adds work when packaging varies "
    "on every row."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    groups = defaultdict(list)
    for row in rows:
        groups[row[0]].append(row)

    weights = {}

    def price(row):
        packaging, _, cents = row[3].rpartition("|")
        unit = weights.get(packaging)
        if unit is None:
            packs, _, grams = packaging.partition("|")
            weight = int(packs) * int(grams)
            unit = weights[packaging] = (weight, weight // 2)
        weight, half = unit
        return (1000 * int(cents) + half) // weight

    left = len(rows) if limit is None else min(limit, len(rows))
    output = []
    for base in sorted(groups):
        offers = groups[base]
        first = offers[0][3]
        # Equal quotes leave the original group order intact.
        if len(offers) > 1 and (first != offers[-1][3] or
                                any(row[3] != first for row in offers)):
            if left == 1:
                output.append(min(offers, key=price))
                break
            if 16 * left < len(offers):
                offers = nsmallest(left, offers, key=price)
            else:
                offers.sort(key=price)

        if len(offers) > left:
            offers = offers[:left]
        left -= len(offers)
        if not left and not output:
            return tuple(offers)
        output.extend(offers)
        if not left:
            break
    return tuple(output)
