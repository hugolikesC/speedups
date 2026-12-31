"""Synthetic concert orders and tour merchandise for a promotional report."""

from random import Random


def generate(seed, n):
    """Return orders, shows, venues, items and variants with their join tree."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    rng = Random(seed)
    show_count = (n + 47) // 48
    venue_count = (show_count + 3) // 4
    tour_count = (show_count + 2) // 3
    desk_count = (n + 63) // 64

    # Orders carry signed ticket quantities. Outlet zero is the web store.
    orders = []
    for _ in range(n):
        quantity = rng.choice((1, 1, 1, 2))
        if rng.randrange(12) == 0:
            quantity = -quantity
        outlet = rng.randint(1, desk_count) if rng.randrange(3) else 0
        orders.append((quantity, rng.randrange(show_count), outlet, rng.randrange(3)))

    # Consecutive stops share a tour. Tours rotate through the venues.
    shows = [(rng.choice((1, 1, 1, 2)), show, show % venue_count, show // 3)
             for show in range(show_count)]
    venues = [(int(rng.randrange(10) != 0), venue, venue // 2, venue % 2)
              for venue in range(venue_count)]

    # Both child tables must fit even in a very small sample.
    items = []
    item_limit = n // tour_count
    for tour in range(tour_count):
        for _ in range(min(item_limit, rng.randint(4, 10))):
            items.append((rng.randint(1, 2), tour, len(items), rng.randrange(4)))

    variants = []
    size_limit = min(5, n // len(items))
    for _, _, sku, kind in items:
        colour = rng.randrange(8)
        # Shirts and hoodies have sizes. Posters and pins are one-size.
        sizes = range(1, size_limit + 1) if kind < 2 else (0,)
        for size in sizes:
            variants.append((int(rng.randrange(8) != 0), sku, colour, size))

    tables = []
    for rows in (orders, shows, venues, items, variants):
        rng.shuffle(rows)
        tables.append(tuple(rows))
    edges = ((0, 1, 1), (1, 2, 1), (1, 3, 1), (3, 2, 1))
    return tuple(tables), edges, 2
