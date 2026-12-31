"""Sum the fixed four-category tour margin over all physical row choices."""

_MARGIN = (
    "-",
    (
        "*",
        ("-", ("col", 0, 0), ("col", 0, 1)),
        (
            "-",
            (
                "+",
                ("+", ("*", ("col", 1, 0), ("col", 2, 0)), ("*", ("col", 1, 1), ("col", 2, 1))),
                ("+", ("*", ("col", 1, 2), ("col", 2, 2)), ("*", ("col", 1, 3), ("col", 2, 3))),
            ),
            ("*", 100, ("col", 0, 2)),
        ),
    ),
    ("*", 100, ("col", 0, 3)),
)


def _totals(rows):
    if len(rows) == 1:
        return rows[0]
    a = b = c = d = 0
    for x, y, z, w in rows:
        a += x
        b += y
        c += z
        d += w
    return a, b, c, d


def solve(tables, expr):
    if expr != _MARGIN:
        raise ValueError("expected the four-category tour margin expression")
    if not all(tables):
        return 0

    departures, mixes, cards = tables[0], tables[1], tables[2]
    seats = costs = 0
    for capacity, held, rider, fixed in departures:
        available = capacity - held
        seats += available
        costs += available * rider + fixed

    # Departure costs recur for every choice of mix and fare card.
    result = -100 * len(mixes) * len(cards) * costs
    if seats:
        # A zero vector on the smaller side makes the whole dot product zero.
        if len(mixes) > len(cards):
            mixes, cards = cards, mixes
        a, b, c, d = _totals(mixes)
        if a or b or c or d:
            x, y, z, w = _totals(cards)
            result += seats * (a * x + b * y + c * z + d * w)

    if len(tables) > 3:
        for unused in tables[3:]:
            result *= len(unused)
    return result
