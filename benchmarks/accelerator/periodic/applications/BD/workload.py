"""A duplex print farm with a drying interval and four cartridge meters."""


def generate(seed, ticks):
    """Create a repeating job manifest independent of the requested horizon."""
    cursor = 1 + seed % 2_147_483_646

    def draw(limit):
        nonlocal cursor
        cursor = (cursor * 48271) % 2_147_483_647
        return cursor % limit

    # Each stock design has paired front and reverse CMYK recipes in
    # microlitres per sheet. Text-heavy backs use relatively more black.
    designs = (
        ((8, 6, 5, 3), (2, 2, 1, 9)),
        ((3, 4, 2, 12), (1, 1, 1, 6)),
        ((13, 7, 9, 5), (4, 3, 6, 5)),
        ((4, 11, 8, 6), (2, 5, 3, 6)),
        ((7, 8, 11, 7), (3, 2, 3, 7)),
    )
    sizes = (100, 160, 200, 250, 400, 500, 800, 1000, 1500)
    period = 4 + draw(6)
    jobs = []
    for _ in range(period):
        sheets = sizes[draw(len(sizes))]
        proofs = 1 + draw(5)
        front, reverse = designs[draw(len(designs))]
        jobs.append((sheets, proofs, front, reverse))

    # The three batches on the floor include outstanding replacement copies.
    feed = jobs[0][0] + jobs[0][1] + draw(13)
    drying = jobs[-1][0] + draw(13)
    ready = jobs[-2][0] + draw(13)
    completed = 6000 + draw(11000)
    meters = tuple(completed * (6 + draw(15)) + draw(500) for _ in range(4))
    state = (feed, drying, ready, completed, *meters)

    schedule = []
    for phase in range(period):
        incoming = jobs[(phase + 1) % period]
        load = incoming[0] + incoming[1]
        _, proofs, front, _ = jobs[phase]
        reverse = jobs[phase - 2][3]
        rows = [
            (0, 0, 0, 0, 0, 0, 0, 0, load),
            (1, 0, 0, 0, 0, 0, 0, 0, -proofs),
            (0, 1, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 1, 1, 0, 0, 0, 0, 0),
        ]
        for colour in range(4):
            prime = 10 + draw(70)
            row = [front[colour], 0, reverse[colour], 0, 0, 0, 0, 0, prime]
            row[4 + colour] = 1
            rows.append(tuple(row))
        schedule.append(tuple(rows))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Charge both presses from the batches in place at the start of a tick."""
    if not ticks:
        return state
    feed, drying, ready, completed, cyan, magenta, yellow, black = state
    periods, tail = divmod(ticks, len(schedule))
    for turn in range(periods + bool(tail)):
        phases = schedule if turn < periods else schedule[:tail]
        for load, proof, _, _, c, m, y, k in phases:
            cyan += c[0] * feed + c[2] * ready + c[8]
            magenta += m[0] * feed + m[2] * ready + m[8]
            yellow += y[0] * feed + y[2] * ready + y[8]
            black += k[0] * feed + k[2] * ready + k[8]
            completed += ready
            feed, drying, ready = load[8], feed + proof[8], drying
    return feed, drying, ready, completed, cyan, magenta, yellow, black
