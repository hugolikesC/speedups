"""Forecast signed feed movement for shop return-label printers."""


def generate(seed, n, m, horizon):
    """Return printer phases, net millimetres per phase and forecast requests."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(stop):
        # Advance once even for a singleton interval. The number of draws
        # never depends on the requested forecast length.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * stop) >> 64

    nxt = []
    cost = []
    entries = []
    while len(nxt) < n:
        base = len(nxt)
        remaining = n - base
        size = min(remaining, 12 + draw(49))
        if remaining - size < 9:
            size = remaining

        # A repeating batch shares one cutter offset. Reserve the last
        # two to four slots for setup when the printer has enough states.
        labels = max(1, (size - 2) // 3)
        run = min(size, 3 * labels)
        overhang = 6 + draw(11)
        entries.append(base)
        for _ in range(labels):
            length = (76, 102, 152, 203)[draw(4)]
            if run == 1:
                cost.append(length)
            elif run == 2:
                cost.extend((length + overhang, -overhang))
            else:
                cost.extend((length, overhang, -overhang))
        nxt.extend(range(base + 1, base + run))
        nxt.append(base)

        # Roll changes, jam clearance and wake-up all lead to alignment.
        # Alignment enters the batch at its first print phase.
        align = base + run
        setup = (3 + draw(16), 70 + draw(71), 20 + draw(41), 0)
        for phase in range(size - run):
            entries.append(align + phase)
            cost.append(setup[phase])
            nxt.append(base if phase == 0 else align)

    low = horizon // 2
    queries = []
    for request in range(m):
        # Some forecasts begin on a fresh batch or at a setup event.
        start = entries[draw(len(entries))] if draw(4) == 0 else draw(n)
        steps = horizon if request == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Report the next phase and signed stock movement for each request."""
    answers = []
    for phase, steps in queries:
        movement = 0
        for _ in range(steps):
            movement += cost[phase]
            phase = nxt[phase]
        answers.append((phase, movement))
    return tuple(answers)
