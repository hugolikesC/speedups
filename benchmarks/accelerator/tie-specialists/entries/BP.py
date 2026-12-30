"""Stable selection of rehearsal rooms by start minute and hire fee."""

from itertools import islice
from operator import itemgetter


TITLE = "Stable cutoff for rehearsal room quotes"
IDEA = (
    "Keep at most twice the requested number of offers and skip later quotes "
    "that tie or trail the current cutoff. When all retained rooms start "
    "together, only fees need sorting until an earlier start qualifies, "
    "but steadily falling fees force frequent sorting."
)


def _trim(offers, count, mixed):
    # Stable passes put earlier starts first and lower fees first within them.
    offers.sort(key=itemgetter(2))
    if mixed:
        offers.sort(key=itemgetter(1))
    del offers[count:]
    last = offers[-1]
    return last[1], last[2], offers[0][1] != last[1]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(1, 2)),)

    n = len(rows)
    count = n if limit is None or limit >= n else limit
    capacity = 2 * count
    offers = list(rows[:capacity])
    start, fee, mixed = _trim(offers, count, True)
    if capacity >= n:
        return tuple(offers)

    for row in islice(rows, capacity, None):
        # The retained prefix already beats every later tie at the cutoff.
        if row[1] == start:
            if row[2] >= fee:
                continue
        elif row[1] > start:
            continue
        else:
            mixed = True
        offers.append(row)
        if len(offers) == capacity:
            start, fee, mixed = _trim(offers, count, mixed)

    if len(offers) > count:
        _trim(offers, count, mixed)
    return tuple(offers)
