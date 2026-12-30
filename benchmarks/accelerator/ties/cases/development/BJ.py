import random


TITLE = "Construction cost review by trade and building"
DESCRIPTION = (
    "An estimator sorts line items alphabetically by trade, then by building number "
    "and decreasing cost in cents, keeping input order on ties."
)

_TRADES = (
    "Earthworks", "Concrete", "Masonry", "Carpentry",
    "Electrical", "Plumbing", "Roofing", "Painting",
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    package = 0
    while len(rows) < n:
        remaining = n - len(rows)
        # Reserve at least 16 lines for the next package whenever we split.
        size = remaining if remaining < 32 else rng.randint(16, min(64, remaining - 16))
        building, trade = divmod(package, len(_TRADES))
        label = f"{_TRADES[trade]} B{building + 1:02d}"
        for _ in range(size):
            # Preliminary allowances are rounded to the nearest 250 dollars.
            cost_cents = rng.randint(1, 80) * 25000
            rows.append((label, cost_cents, len(rows) + 1))
        package += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return max(1, n // 100)
