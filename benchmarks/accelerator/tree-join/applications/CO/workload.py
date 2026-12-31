"""Bookshop orders, contributor credits and shipment postings."""

from random import Random


def _catalogue(rng, n):
    titles = (n + 5) // 6
    budget = n // titles
    editions = []
    credits = []
    for title in range(titles):
        formats = min(budget, rng.randrange(1, 4))
        for binding in range(formats):
            eligible = 0 if rng.randrange(12) == 0 else 1
            editions.append((eligible, title, binding, len(editions)))

        count = min(budget, rng.choice((1, 1, 1, 1, 2, 2, 3, 4)))
        authors = rng.sample(range(3 * titles + 1), count)
        for position, author in enumerate(authors):
            points = 2 if position == 0 else 1
            credits.append((points, author, title, position))
    return tuple(editions), tuple(credits)


def generate(seed, n):
    """Build a book distributor's ledger with n order lines."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer n from 1 through 8192")
    rng = Random(seed)
    editions, credits = _catalogue(rng, n)
    shops = (n + 63) // 64
    orders = []
    lines = []
    postings = []
    batch = 0
    while len(lines) < n:
        size = min(rng.randrange(10, 25), n - len(lines))
        shop = rng.randrange(shops)
        depot = rng.randrange(4)
        remaining = size
        while remaining:
            order = len(orders)
            direction = -1 if rng.randrange(12) == 0 else 1
            orders.append((direction, order, batch, shop))
            length = min(remaining, rng.randrange(1, 6))
            for offset in range(length):
                copies = 2 if rng.randrange(5) == 0 else 1
                edition = rng.randrange(len(editions))
                lines.append((copies, order, edition, offset))
            remaining -= length

        # Dispatch, reversal and possible redispatch. A hold has no effect.
        status = rng.randrange(10)
        if status == 0:
            history = (0,)
        elif status == 1:
            history = (1, -1)
        elif status == 2:
            history = (1, -1, 1)
        else:
            history = (1,)
        for seq, delta in enumerate(history[:size]):
            postings.append((delta, seq, batch, depot))
        batch += 1

    tables = (tuple(orders), tuple(lines), editions, credits, tuple(postings))
    edges = (
        (0, 1, 1),  # order to lines
        (1, 2, 3),  # line to edition
        (2, 1, 2),  # edition to title credits
        (0, 2, 2),  # order to shipment postings
    )
    return tables, edges, 3
