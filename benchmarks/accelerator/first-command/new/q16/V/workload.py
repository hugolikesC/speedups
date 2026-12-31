"""Scheduled temperature offsets for ceramic studio drying cabinets."""


def generate(seed, n, m, horizon):
    """Return controller transitions, signed tenths of degree-minutes and requests."""
    mask = (1 << 64) - 1
    cursor = seed & mask

    def draw(count):
        nonlocal cursor
        cursor = (2862933555777941757 * cursor + 3037000493) & mask
        return (cursor * count) >> 64

    nxt, cost, entries = [], [], []
    calendars = ((1, 24), (1, 48), (7, 24), (7, 48))
    while len(nxt) < n:
        base = len(nxt)
        available = n - base
        choices = tuple((days, slots) for days, slots in calendars
                        if days * slots <= available)
        if choices:
            days, slots = choices[draw(len(choices))]
        else:
            # A small controller divides one day into coarser intervals.
            days, slots = 1, available
        period = days * slots
        opening = 60 * (7 + draw(3))
        closing = 60 * (16 + draw(4))
        staffed = 8 + draw(18)
        setback = -4 - draw(13)
        entries.append(base + opening * slots // 1440)

        for phase in range(period):
            day, slot = divmod(phase, slots)
            begin = 1440 * slot // slots
            end = 1440 * (slot + 1) // slots
            middle = (begin + end) // 2
            if day >= 5:
                delta = setback
            elif opening <= middle < closing:
                delta = staffed
            elif opening - 60 <= middle < opening:
                delta = (staffed + setback) // 2
            else:
                delta = setback
            cost.append((end - begin) * delta)
            nxt.append(base + (phase + 1) % period)

        # A temporary hold starts at opening or closing and rejoins the
        # calendar at the time the hold expires. Store countdowns backwards.
        spare = available - period
        holds = min(spare, (1 + draw(3)) * (slots // 8))
        if spare - holds < 24:
            holds = spare
        while holds:
            length = min(holds, 1 + draw(slots // 6))
            day = draw(min(5, days))
            if draw(2):
                minute, delta = closing, staffed
            else:
                minute, delta = opening, setback
            start = day * slots + minute * slots // 1440
            resume = base + (start + length) % period
            for _ in range(length):
                nxt.append(resume)
                cost.append(delta * (1440 // slots))
                resume = len(nxt) - 1
            entries.append(resume)
            holds -= length

    low = horizon // 2
    queries = []
    for index in range(m):
        if draw(3) == 0:
            start = entries[draw(len(entries))]
        else:
            start = draw(n)
        # Even a unit range consumes a draw, keeping all starts invariant.
        steps = horizon if index == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        append((state, total))
    return tuple(answers)
