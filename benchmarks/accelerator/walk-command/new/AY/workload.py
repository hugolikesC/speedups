"""Weekly replenishment for a shop with recurring seasonal demand."""


def generate(seed, n, m, horizon):
    """Return review transitions, net costs in cents and planning requests."""
    if not (1 <= n <= 200_000 and 0 <= m <= 200_000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid planning dimensions")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * bound) >> 64

    nxt, cost, catalog = [], [], []
    while len(nxt) < n:
        # A line occupies one row for each week and opening carton count.
        # Absorb small remainders into the last line's shelves.
        remaining = n - len(nxt)
        period = (13, 26, 52, 52, 52)[draw(5)]
        size = period * (9 + draw(18))
        if remaining - size < 13 * 6:
            size = remaining
        weeks = min(period, max(1, size // 6))
        levels, wider = divmod(size, weeks)
        first = len(nxt)
        starts = [first + w * levels + min(w, wider) for w in range(weeks)]

        peak = draw(weeks)
        span = max(1, weeks // 8 + draw(max(1, weeks // 8)))
        base = 1 + draw(4)
        lift = 2 + draw(6)
        demand = []
        for w in range(weeks):
            gap = abs(w - peak)
            distance = min(gap, weeks - gap)
            surge = lift * max(0, span - distance) // span
            demand.append(base + surge + int(draw(6) == 0))

        reserve = 1 + draw(3)
        lot = min(1 + draw(4), max(1, levels - 1))
        truck_lots = (base + lot - 1) // lot + 1 + draw(2)
        wholesale = 2500 + 100 * draw(51)
        retail = wholesale * (120 + draw(31)) // 100
        delivery = 500 + 50 * draw(31)
        storage = 5 + draw(16)
        credit = 100 + 25 * draw(9)
        reviews = []
        for w, sales in enumerate(demand):
            following = (w + 1) % weeks
            capacity = levels - 1 + int(w < wider)
            trigger = min(capacity, sales + reserve)
            target = min(capacity, sales + demand[following] + reserve)
            reviews.append((starts[w], trigger, capacity))
            for on_hand in range(capacity + 1):
                received = 0
                if on_hand < trigger:
                    lots = (target - on_hand + lot - 1) // lot
                    room = (capacity - on_hand) // lot
                    received = lot * min(lots, room, truck_lots)
                available = on_hand + received
                sold = min(available, sales)
                left = available - sold
                # Demand is positive and capacity falls by at most one.
                # Even a full shelf fits the following week's state space.
                nxt.append(starts[following] + left)
                payment = received * wholesale + (delivery if received else 0)
                cost.append(payment + left * storage + (sales - sold) * credit - sold * retail)
        catalog.append((reviews, peak, span))

    # Popular lines and reviews leading into the peak attract more requests.
    starts = []
    popular = (len(catalog) + 4) // 5
    for _ in range(m):
        line = draw(popular if draw(3) == 0 else len(catalog))
        reviews, peak, span = catalog[line]
        if draw(3) == 0:
            week = (peak - draw(span + 1)) % len(reviews)
        else:
            week = draw(len(reviews))
        first, trigger, capacity = reviews[week]
        kind = draw(10)
        if kind < 2:
            stock = 0
        elif kind < 6:
            stock = max(0, trigger - 1 - draw(2))
        else:
            stock = draw(capacity + 1)
        starts.append(first + stock)

    low = horizon // 2
    queries = tuple(
        (x, horizon if i == 0 else low + draw(horizon - low + 1))
        for i, x in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Follow each requested review and charge its departure state."""
    answers = []
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        answers.append((x, total))
    return tuple(answers)
