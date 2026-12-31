"""Scheduled work tickets for furniture finishing bays."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid ticket count, request count or horizon")

    # A fixed integer stream keeps the synthetic job cards reproducible.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    # Consecutive tickets normally follow one another. Only startup choices
    # and the return to the first batch need different successors.
    nxt = list(range(1, n + 1))
    seconds = []
    entries = []
    batches = []
    while len(seconds) < n:
        start = len(seconds)
        coats = 1 + draw(3)
        hold = 300 + 60 * draw(11)
        cure = 1800 + 900 * draw(7)
        tickets = 4 + 3 * (coats - 1)
        end = start + 4 + (3 + draw(18)) * tickets
        if n - end < 8:
            end = n

        if end - start >= 8:
            # Cold setup and a sample panel, or a shorter shift restart.
            # Both paths enter the same approval operation.
            entries.extend((start, start + 2))
            seconds.extend((
                600 + 60 * draw(11),
                300 + 30 * draw(9),
                120 + 30 * draw(5),
                60 + 15 * draw(7),
            ))
            nxt[start + 1] = start + 3

        first_batch = len(seconds)
        while len(seconds) < end:
            batches.append(len(seconds))
            panels = 1 + draw(12)
            prepare = 60 + panels * (25 + draw(26))
            apply = 45 + panels * (12 + draw(19))
            smooth = 30 + panels * (8 + draw(10))
            inspect = 40 + panels * (7 + draw(8))
            operations = [prepare]
            for _ in range(coats - 1):
                operations.extend((apply, hold, smooth))
            operations.extend((apply, cure, inspect))

            # A short final card can record several consecutive operations
            # together. Preserve the full duration of that batch.
            room = end - len(seconds)
            if room < len(operations):
                operations[room - 1:] = [sum(operations[room - 1:])]
            seconds.extend(operations)
        nxt[end - 1] = first_batch

    # An operator can plan from startup, a batch boundary or a live ticket.
    # Draw all starting points before assigning observation lengths.
    starts = []
    for _ in range(m):
        kind = draw(10)
        if kind < 2 and entries:
            ticket = entries[draw(len(entries))]
        elif kind < 7:
            ticket = batches[draw(len(batches))]
        else:
            ticket = draw(n)
        starts.append(ticket)

    low = horizon // 2
    counts = horizon - low + 1
    queries = tuple(
        (ticket, horizon if i == 0 else low + draw(counts))
        for i, ticket in enumerate(starts)
    )
    return tuple(nxt), tuple(seconds), queries


def direct(nxt, cost, queries):
    results = []
    for ticket, count in queries:
        elapsed = 0
        for _ in range(count):
            elapsed += cost[ticket]
            ticket = nxt[ticket]
        results.append((ticket, elapsed))
    return tuple(results)
