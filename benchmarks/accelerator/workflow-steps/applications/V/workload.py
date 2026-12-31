"""Replay ticket stages at independent single-barista café counters."""


def generate(seed, n, m, horizon):
    """Return next stage IDs, busy seconds per stage and replay requests."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(count):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * count) >> 64

    # Nominal seconds, from order entry to handoff. Very small examples
    # bundle tasks. Longer tickets separate grinding, pulling a shot,
    # steaming milk and packing a pastry.
    menu = (
        (28,),
        (22, 6),
        (12, 10, 6),
        (13, 8, 25, 8),
        (14, 8, 25, 20, 8),
        (15, 8, 25, 20, 16, 9),
    )
    tickets = []
    seconds = []
    while len(seconds) < n:
        tickets.append(len(seconds))
        space = n - len(seconds)
        # Leave at least three stages available for another whole ticket.
        width = space if space <= 6 else 3 + draw(min(4, space - 5))
        for base in menu[width - 1]:
            seconds.append(base + draw(7) - 3)

    count = len(tickets)
    tickets.append(n)  # Exclusive end of the last ticket.
    nxt = list(range(1, n + 1))
    heads = []
    first = 0
    while first < count:
        # Keep the last few tickets with this counter if necessary.
        width = 12 + draw(49)
        if count - first < width + 8:
            width = count - first
        end = first + width
        regular = width if width < 4 else (width + 1) // 2 + draw(width // 3 + 1)
        boundary = first + regular
        heads.append(tickets[first])
        nxt[tickets[boundary] - 1] = tickets[first]

        # Each optional group order clears once, then rejoins this
        # counter's regular schedule at the start of an ordinary ticket.
        while boundary < end:
            heads.append(tickets[boundary])
            boundary = min(end, boundary + 1 + draw(7))
            nxt[tickets[boundary] - 1] = tickets[first + draw(regular)]
        first = end

    # Save queue starts, individual tickets and some mid-service resumes.
    # Complete this selection before using the horizon.
    starts = []
    for _ in range(m):
        checkpoint = draw(5)
        if checkpoint == 0:
            starts.append(heads[draw(len(heads))])
        elif checkpoint == 1:
            starts.append(draw(n))
        else:
            starts.append(tickets[draw(count)])
    low = horizon // 2
    span = horizon - low + 1
    queries = tuple(
        (start, horizon if i == 0 else low + draw(span))
        for i, start in enumerate(starts)
    )
    return tuple(nxt), tuple(seconds), queries


def direct(nxt, cost, queries):
    """Report the next stage and elapsed busy seconds for every replay."""
    answers = []
    append = answers.append
    for stage, steps in queries:
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[stage]
            stage = nxt[stage]
        append((stage, elapsed))
    return tuple(answers)
