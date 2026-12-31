"""Estimate net car hire and movement costs for pooled freight wagons."""


def generate(seed, n, m, horizon):
    # Every draw advances once, even for a single available choice.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * width) >> 64

    # Dispatch identifiers follow neither track order nor pool boundaries.
    ids = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        ids[i], ids[j] = ids[j], ids[i]

    nxt = [0] * n
    cost = [0] * n
    depot = []
    releases = []
    cursor = 0

    def movement(miles, loaded):
        # The pool's agreement covers car hire, mileage and yard work.
        days = (miles + 299) // 300
        handling = 2000 + draw(2501)
        invoice = days * daily + miles * mileage + handling
        return invoice - (6200 + miles * allowance if loaded else 0)

    def approach(destination, count, spread):
        # Construct a return path back from its receiving yard.
        nonlocal cursor
        for _ in range(min(count, n - cursor)):
            dispatch = ids[cursor]
            cursor += 1
            nxt[dispatch] = destination
            cost[dispatch] = movement(15 + draw(spread), draw(5) == 0)
            destination = dispatch
        return destination

    while cursor < n:
        # Dedicated fleets find fewer return loads than mixed fleets.
        daily = 3500 + draw(3501)
        mileage = 12 + draw(10)
        allowance = 39 + draw(24)
        backhaul = (1, 2, 5, 7)[draw(4)]
        round_trips = 1 + draw((4, 4, 12, 27)[draw(4)])
        circuit = ids[cursor:cursor + 2 * round_trips]
        cursor += len(circuit)

        for i in range(0, len(circuit), 2):
            out = circuit[i]
            depot.append(out)
            if i + 1 == len(circuit):
                # A spare slot in the final pool is one overnight hold.
                nxt[out] = circuit[0]
                cost[out] = daily
                break
            inbound = circuit[i + 1]
            miles = 80 + draw(821)
            nxt[out] = inbound
            nxt[inbound] = circuit[(i + 2) % len(circuit)]
            cost[out] = movement(miles, True)
            cost[inbound] = movement(miles, draw(10) < backhaul)

        # Several sidings can share the final approach to a depot.
        if cursor == n:
            break
        for _ in range(1 + draw(1 + round_trips // 2)):
            target = circuit[2 * draw(round_trips)]
            yard = approach(target, 1 + draw(4), 390)
            if cursor == n:
                releases.append(yard)
                break
            for _ in range(2 + draw(4)):
                hops = 1 + draw(3) if draw(5) else 4 + draw(6)
                releases.append(approach(yard, hops, 130))
                if cursor == n:
                    break
            if cursor == n:
                break

    low = horizon // 2
    queries = []
    remaining = 0
    for i in range(m):
        # Cars released together share a starting instruction but may have
        # different remaining lease horizons.
        if remaining == 0:
            kind = draw(10)
            if kind < 5:
                start = depot[draw(len(depot))]
            elif kind < 8 and releases:
                start = releases[draw(len(releases))]
            else:
                start = draw(n)
            remaining = 1 if draw(3) == 0 else 2 + draw(6)
        remaining -= 1
        steps = low + draw(horizon - low + 1)
        queries.append((start, horizon if i == 0 else steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        append((x, total))
    return tuple(answers)
