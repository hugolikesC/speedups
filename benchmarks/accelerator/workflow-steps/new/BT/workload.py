"""Predict a reshelving cart's next stop and schedule drift in seconds."""


def generate(seed, n, m, horizon):
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    nxt = [0] * n
    cost = [0] * n
    dispatch = []
    free = 0
    while free < n:
        dock = free
        dispatch.append(dock)
        bays = 2 + draw(3)
        aisles = 3 + draw(5)
        free = min(n, dock + 1 + bays * aisles)
        per_book = 7 + draw(5)
        books = 0
        previous = dock

        # Bay numbers follow shelf labels. The cart reverses direction
        # on alternate aisles so it can turn at the nearest end.
        for aisle, low in enumerate(range(dock + 1, free, bays)):
            high = min(low + bays, free)
            order = range(high - 1, low - 1, -1) if aisle % 2 else range(low, high)
            for bay in order:
                nxt[previous] = bay
                batch = draw(5)
                books += batch
                cost[bay] = batch * per_book + 3 + draw(5) - 26
                previous = bay
            cost[previous] += 3  # Turn at the aisle end.

        nxt[previous] = dock
        cost[dock] = 18 + books + draw(9) - 50
        if previous != dock:
            cost[previous] += 6 + draw(13)  # Push the cart back to loading.

        # Initial delivery lanes from separate desks share an approach
        # to this dock. Later rounds begin at the dock itself.
        approach = dock
        for _ in range(min(n - free, 1 + draw(3))):
            nxt[free] = approach
            cost[free] = 5 + draw(18) - 12
            approach = free
            free += 1
        for _ in range(2 + draw(3)):
            if free == n:
                break
            dispatch.append(free)
            end = min(n, free + 1 + draw(4))
            for lane in range(free, end):
                nxt[lane] = lane + 1 if lane + 1 < end else approach
                cost[lane] = 4 + draw(14) - 10
            free = end

    # Select all dispatches and in-progress carts before assigning horizons.
    starts = [dispatch[draw(len(dispatch))] if draw(5) < 3 else draw(n)
              for _ in range(m)]
    low = horizon // 2
    queries = tuple((s, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, s in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    results = []
    for stop, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[stop]
            stop = nxt[stop]
        results.append((stop, drift))
    return tuple(results)
