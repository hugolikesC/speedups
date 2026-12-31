"""Forecast glaze use for repeating ceramic tile patterns."""


def _sampler(seed):
    """Use a fixed integer sequence and scale to a half-open range."""
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    return pick


def _programs(n, seed):
    # One command covers a millimetre-wide band. A short final program
    # represents a sample cut to the remaining size of the command table.
    sizes = (50, 75, 100, 150, 150, 200, 300, 300, 450, 600, 900, 1200)
    pick = _sampler(3 * seed)
    nxt = []
    cost = []
    designs = []
    while len(nxt) < n:
        home = len(nxt)
        left = n - home
        proof = min(left // 5, 8 + pick(25))
        purge = min(left // 12, 1 + pick(6))
        bands = min(sizes[pick(len(sizes))], left - proof - purge)
        mark = bands // 2
        allowance = 80 + pick(181)
        rim = min(bands // 3, 1 + pick(6))
        period = 7 + pick(42)
        stripe = 1 + pick(period // 2)
        phase = pick(period)
        border, accent, field = 125 + pick(26), 110 + pick(27), 69 + pick(23)

        # Production repeats from the top edge on the next tile.
        for row in range(bands):
            if row < rim or row >= bands - rim:
                level = border
            elif (row + phase) % period < stripe:
                level = accent
            else:
                level = field
            applied = (allowance * level + 50) // 100 + pick(7) - 3
            cost.append(applied - allowance)
            nxt.append(home + row + 1)
        nxt[-1] = home

        # A new glaze is tested on a strip with increasing coverage.
        # After clearing a nozzle, a shorter purge rejoins at a register.
        for row in range(proof):
            level = 55 + 90 * (2 * row + 1) // (2 * proof)
            cost.append((allowance * level + 50) // 100 - allowance)
            nxt.append(len(nxt) + 1 if row + 1 < proof else home)
        for row in range(purge):
            level = 160 - 50 * row // purge
            cost.append((allowance * level + 50) // 100 - allowance)
            nxt.append(len(nxt) + 1 if row + 1 < purge else home + mark)
        designs.append((home, bands, proof, purge, mark))
    return tuple(nxt), tuple(cost), designs


def generate(seed, n, m, horizon):
    """Keep the design, operator and duration streams independent."""
    nxt, cost, designs = _programs(n, seed)
    choose = _sampler(3 * seed + 1)
    length = _sampler(3 * seed + 2)
    low = horizon // 2
    queries = []
    for i in range(m):
        # Operators often try several forecasts for the same design.
        if not i or choose(5) < 2:
            home, bands, proof, purge, mark = designs[choose(len(designs))]
        kind = choose(20)
        if kind < 6:
            start, to_edge = home, bands
        elif kind < 10 and proof:
            start, to_edge = home + bands, proof
        elif 10 <= kind < 13 and purge:
            start, to_edge = home + bands + proof, purge + bands - mark
        else:
            row = choose(bands)
            start, to_edge = home + row, bands - row

        steps = horizon if not i else low + length(horizon - low + 1)
        if i and length(3) == 0 and steps >= to_edge:
            # Some plans stop at the latest tile boundary within budget.
            edge = steps - (steps - to_edge) % bands
            if edge >= low:
                steps = edge
        queries.append((start, steps))
    return nxt, cost, tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for command, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[command]
            command = nxt[command]
        answers.append((command, total))
    return tuple(answers)
