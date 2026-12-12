"""Small tab refreshes, recurring site visits and single-product shipping quotes."""
from datetime import date, timedelta
from functools import partial
from itertools import permutations
from random import Random


def _tabs(seed):
    topics = ("Sales", "Orders awaiting approval", "Returns", "Delivery exceptions",
              "Order history", "Purchase orders in review")
    first = 10000 + seed % 89000
    return [f"{topics[(i + seed) % len(topics)]} #{first + i}" for i in range(24)]


def _label(title):
    """Fit a 20-column ASCII tab, keeping the trailing record number visible."""
    return title if len(title) <= 20 else title[:11] + "..." + title[-6:]


def _visits(seed):
    start = 12 * (1996 + seed % 32) + (seed // 32) % 12
    shift = (seed // 384) % 10
    rows = []
    for site in range(40):
        profile = (7 * site + shift) % 10
        for offset in range(24):
            year, month = divmod(start + offset, 12)
            rows.append([f"Site {site + 1:02d}", year, month + 1,
                         profile % 5, 4 + profile // 5])
    return rows


def _rule(row):
    return row[1], row[2], row[3], row[4]


def _visit_date(row):
    """Fourth or fifth occurrence of a specified weekday, if the month has it."""
    _, year, month, weekday, nth = row
    first = date(year, month, 1)
    day = first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (nth - 1))
    return day.isoformat() if day.month == month else None


# Interior lengths in mm, payload in grams and cost per carton in cents.
_CARTONS = ((230, 160, 110, 2000, 425), (320, 230, 180, 5000, 590),
            (420, 320, 240, 12000, 885), (580, 420, 350, 20000, 1290))


def _orders(seed):
    # Draw from a local stream anew on every build. All product lengths lie
    # in disjoint seven-millimetre intervals. No lookup keys are precomputed.
    draw = Random(seed).random
    catalog = [(75 + 7 * i + int(draw() * 7), 40 + int(draw() * 210),
                28 + int(draw() * 135), 80 + int(draw() * 3600)) for i in range(32)]
    quantities = (1, 2, 3, 6, 12, 24)
    orders = []
    for _ in range(256):
        limit = 8 if draw() < 0.5 else len(catalog)
        product = catalog[int(draw() * limit)]
        orders.append((*product, quantities[int(draw() * len(quantities))]))
    return orders


def _quote(order):
    """One carton type and one uniform axis-aligned orientation per order."""
    x, y, z, grams, units = order
    best = None
    for code, (a, b, c, payload, price) in enumerate(_CARTONS):
        grid = max((a // i) * (b // j) * (c // k) for i, j, k in permutations((x, y, z)))
        capacity = min(grid, payload // grams)
        if capacity:
            count = (units + capacity - 1) // capacity
            offer = count * price, count, code
            if best is None or offer < best:
                best = offer
    return best


def cases(seed):
    """Use a reproducible integer seed. Each factory returns a fresh list."""
    draw = Random(str(seed)).random
    a, b, c = (int(draw() * (1 << 53)) for _ in range(3))
    yield "m-tabs", _label, partial(_tabs, a), None
    yield "m-visits", _visit_date, partial(_visits, b), _rule
    yield "m-cartons", _quote, partial(_orders, c), None
