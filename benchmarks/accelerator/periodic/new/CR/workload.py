"""Track photo paper rolls on printers that rotate through a gallery."""


def _rotation(usage):
    # Locations 0 through 3 take turns sending their printer to the bench.
    steps = []
    for service, loads in enumerate(usage):
        rows = []
        for destination in range(5):
            if destination == service:
                source = 4
            elif destination == 4:
                source = service
            else:
                source = destination
            used = loads[source] if source < 4 else 0
            rows.append(tuple(int(j == source) for j in range(5)) + (used,))
        steps.append(tuple(rows))
    return tuple(steps)


def generate(seed, ticks):
    """Select a fixed programme and opening meter readings for an integer seed."""
    # A fixed stride spreads consecutive seeds across the catalogue. The
    # mixed-radix choices are independent of library sampling algorithms.
    catalogue = 1_000_003_000_033_057 * seed + 216_745_083_913_481

    def choice(count):
        nonlocal catalogue
        catalogue, index = divmod(catalogue, count)
        return index

    usage = tuple(
        tuple(3 + choice(4) if site == busy else 1 + choice(2) for site in range(4))
        for busy in range(4)
    )
    state = tuple(12 + choice(110) for _ in range(5))
    return state, _rotation(usage), ticks


def direct(state, schedule, ticks):
    """Replay the four service swaps using local counters in destination order."""
    if not ticks:
        return state
    foyer, hall, studio, shop, bench = state
    _, a1, a2, a3, a4 = (row[-1] for row in schedule[0])
    b0, _, b2, b3, b4 = (row[-1] for row in schedule[1])
    c0, c1, _, c3, c4 = (row[-1] for row in schedule[2])
    d0, d1, d2, _, d4 = (row[-1] for row in schedule[3])

    rounds, tail = divmod(ticks, 4)
    for _ in range(rounds):
        foyer, bench = bench, foyer + a4
        hall += a1
        studio += a2
        shop += a3

        hall, bench = bench, hall + b4
        foyer += b0
        studio += b2
        shop += b3

        studio, bench = bench, studio + c4
        foyer += c0
        hall += c1
        shop += c3

        shop, bench = bench, shop + d4
        foyer += d0
        hall += d1
        studio += d2

    if tail:
        foyer, bench = bench, foyer + a4
        hall += a1
        studio += a2
        shop += a3
    if tail >= 2:
        hall, bench = bench, hall + b4
        foyer += b0
        studio += b2
        shop += b3
    if tail == 3:
        studio, bench = bench, studio + c4
        foyer += c0
        hall += c1
        shop += c3
    return foyer, hall, studio, shop, bench
