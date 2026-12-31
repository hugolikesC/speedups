"""Compare dry ingredient deliveries from a shared wholesale depot."""


def _prices():
    # One branch order, one ingredient quote, one vehicle and one loading slot.
    bags, km = ("col", 0, 2), ("col", 0, 3)
    per_kg, bagging, picking = (("col", 1, i) for i in (1, 2, 3))
    callout, per_km = ("col", 2, 2), ("col", 2, 3)
    setup, per_bag, crew = (("col", 3, i) for i in (1, 2, 3))

    goods = ("+", picking, ("*", bags, ("+", ("*", 25, per_kg), bagging)))
    travel = ("+", callout, ("*", ("*", 2, km), per_km))
    loading = ("*", crew, ("+", setup, ("*", bags, per_bag)))
    return ("+", goods, ("+", travel, loading))


def generate(seed, n):
    """Return order lines, wholesale bids, truck quotes and dock slots."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 order lines")

    # Use integer draws with a fixed recurrence across Python versions.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    # Price in cents per kilogram and usual order size in four-sack lots.
    products = ((72, 18), (91, 12), (115, 8), (54, 4), (134, 6), (108, 10))
    bid_count = (n + 7) // 8
    kinds = min(len(products), bid_count)
    branches = tuple((4 + draw(73), 1 + draw(2)) for _ in range((n + 19) // 20))

    def order():
        branch = draw(len(branches))
        distance, scale = branches[branch]
        kind = draw(kinds)
        bags = 4 * scale * (1 + draw(products[kind][1]))
        return branch, kind, bags, distance

    def quote(kind):
        base, _ = products[kind]
        packing = 12 + draw(34)
        return kind, base + draw(17) - 8, packing, 150 + draw(501)

    def vehicle():
        capacity = (12, 24, 32, 48, 64, 80, 120, 160)[draw(8)]
        height = 200 + 25 * (capacity // 24 + draw(2))
        callout = 1200 + 16 * capacity + draw(501)
        per_km = 35 + capacity // 2 + draw(12)
        return capacity, height, callout, per_km

    def dock():
        clearance = 225 + 25 * draw(8)
        crew_rate = 1 + draw(3)
        seconds = 18 - 4 * crew_rate + draw(5)
        return clearance, 120 + draw(361), seconds, crew_rate

    orders = tuple(order() for _ in range(n))
    bids = tuple(quote(i % kinds) for i in range(bid_count))
    trucks = tuple(vehicle() for _ in range((n + 15) // 16))
    docks = tuple(dock() for _ in range((n + 31) // 32))
    edges = ((0, 1, "==", 0), (0, 2, "<=", 0), (2, 1, "<=", 0))
    return (orders, bids, trucks, docks), edges, 0, _prices()
