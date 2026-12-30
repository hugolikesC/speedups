"""Stable menu selection by whole ten-won price bands."""

from math import isqrt
from operator import itemgetter


TITLE = "Whole price bands from a checked sample cutoff"
IDEA = (
    "Use sampled prices to propose a ceiling, retain whole ten-won bands and "
    "check that enough offers remain before sorting by preparation time and band. "
    "A skewed sample can require another scan, and a crowded boundary band "
    "can leave most of the menu to sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit == 1:
        cheapest = min(rows, key=itemgetter(2))[2]
        ceiling = (cheapest // 10 + 1) * 10
        return (min((row for row in rows if row[2] < ceiling), key=secondary),)

    one_band = False
    if limit is None or 8 * limit > n:
        kept = list(rows)
    else:
        price = itemgetter(2)
        # The stride never exceeds n // limit, so the sample has at least
        # limit entries. A lower pivot often gives a much smaller candidate set.
        stride = 2 * isqrt(n // limit)
        sample = sorted(map(price, rows[::stride]))
        pivot = min(limit - 1, 2 * (limit // stride) + 2)
        ceiling = (sample[pivot] // 10 + 1) * 10
        kept = [row for row in rows if row[2] < ceiling]
        if len(kept) < limit:
            ceiling = (sample[limit - 1] // 10 + 1) * 10
            kept = [row for row in rows if row[2] < ceiling]

        # Tighten an overly generous bound before computing any wait times.
        if len(kept) > 8 * limit:
            prices = sorted(map(price, kept))
            exact = (prices[limit - 1] // 10 + 1) * 10
            if exact < ceiling:
                kept = [row for row in kept if row[2] < exact]
            one_band = prices[0] >= exact - 10

    # Filtering preserves menu order. Stable passes preserve it on full ties.
    kept.sort(key=secondary)
    if not one_band:
        kept.sort(key=primary)
    if limit is not None:
        del kept[limit:]
    return tuple(kept)
