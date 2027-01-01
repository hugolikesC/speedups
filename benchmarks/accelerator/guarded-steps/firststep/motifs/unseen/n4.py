"""Count ordered view-cart pairs and view-cart-sale triples in a product event log."""


def solve(data, seed):
    view = seed % 254
    views = 0
    carts = 0
    sales = 0
    for x in data:
        if x == view:
            views += 1
        elif x == view + 1:
            carts += views
        elif x == view + 2:
            sales += carts
    return carts, sales


def control(data, seed):
    first = seed % 254
    # Every triple has one middle event with independent choices on each side.
    remaining = data.count(first + 2)
    start = prior = pairs = triples = 0
    while True:
        at = data.find(first + 1, start)
        if at < 0:
            return pairs, triples
        prior += data.count(first, start, at)
        remaining -= data.count(first + 2, start, at)
        pairs += prior
        triples += prior * remaining
        start = at + 1
