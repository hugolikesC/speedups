"""Compare production quotes for duplex manuals, grouped by paper stock."""


def _formula():
    copies, leaves, price = (("col", 0, i) for i in (1, 2, 3))
    sheet_rate, waste, freight = (("col", 1, i) for i in (1, 2, 3))
    side_rate, setup_sheets, press_fee = (("col", 2, i) for i in (1, 2, 3))
    bind_rate, bind_fee = ("col", 3, 1), ("col", 3, 2)
    front, back, cover_fee = (("col", 4, i) for i in (1, 2, 3))

    finishing = ("+", bind_rate, ("+", front, back))
    fixed = ("+", ("+", freight, press_fee), ("+", bind_fee, cover_fee))
    net_cents = ("-", ("*", copies, ("-", price, finishing)), fixed)

    good_sheets = ("*", copies, leaves)
    paper = ("*", sheet_rate, ("+", good_sheets, ("+", waste, setup_sheets)))
    printing = ("*", ("*", 2, good_sheets), side_rate)
    return "-", ("*", 10, net_cents), ("+", paper, printing)


def generate(seed, n):
    """Return print jobs, supplier offers, compatibility rules and margin."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")

    # Fixed integer recurrence keeps samples independent of library versions.
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    stocks = min(64, (n + 5) // 6)
    families = min(24, (n + 7) // 8)
    runs = (10, 25, 50, 100, 150, 250, 500, 1000)
    sizes = (16, 24, 32, 48, 64, 80, 96, 120, 160)

    jobs = []
    for _ in range(n):
        stock = draw(stocks)
        copies = runs[draw(len(runs))]
        leaves = sizes[draw(len(sizes))]
        per_leaf = 8 if copies < 50 else 6 if copies < 250 else 4
        price = 190 + per_leaf * leaves + (stock % 4) * leaves // 4
        jobs.append((stock, copies, leaves, price + 1000 // copies + draw(51)))

    # Stock quotes include a per-sheet rate, sample sheets and delivery.
    papers = []
    for i in range((n + 1) // 2):
        stock = i % stocks
        rate = 7 + 2 * (stock % 4) + draw(7)
        papers.append((stock, rate, draw(9), 200 + draw(801)))

    # A walk-in digital press has no volume threshold. Longer runs can
    # unlock lower side rates in exchange for higher setup costs.
    presses = [(1, 32 + draw(10), 2 + draw(4), 250 + draw(251))]
    thresholds = (25, 50, 100, 250, 500)
    for _ in range(1, (n + 7) // 8):
        tier = draw(len(thresholds))
        presses.append((thresholds[tier], 26 - 4 * tier + draw(5),
                        5 + 6 * tier + draw(5), 600 + 900 * tier + draw(401)))

    # Capacity is measured in interior sheets after reserving the covers.
    capacities = (24, 48, 64, 96, 120, 160)
    binders = []
    for i in range((n + 7) // 8):
        cap = capacities[draw(len(capacities))] if i else max(capacities)
        binders.append((cap, 50 + cap // 4 + draw(31), 200 + draw(601), i % families))

    covers = []
    for i in range((n + 3) // 4):
        family = i % families
        finish = 3 * (family % 4)
        covers.append((family, 15 + finish + draw(19), 9 + finish + draw(16), draw(401)))

    tables = tuple(map(tuple, (jobs, papers, presses, binders, covers)))
    edges = (
        (0, 0, "==", 0),
        (0, 1, ">=", 0),
        (0, 2, "<=", 0),
        (3, 3, "==", 0),
    )
    return tables, edges, 0, _formula()
