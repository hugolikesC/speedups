"""Project net paper savings under a deterministic print spooler policy."""


def generate(seed, n, m, horizon):
    """Build press rotations, temporary rush queues and restart requests."""
    state = seed % 2147483646 + 1

    def draw(limit):
        # Scaling by the limit changes only the result, never the next state.
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    nxt = [0] * n
    cost = [0] * n
    stock = bytearray(n)
    heads = []
    base = 0
    while base < n:
        size = min(n - base, 48 + draw(593))
        end = base + size
        normal_end = base + max(1, size * (5 + draw(4)) // 10)
        trays = ([], [], [])
        for ticket in range(base, end):
            paper = draw(3)
            stock[ticket] = paper
            if ticket < normal_end:
                trays[paper].append(ticket)
            pages = 1 + draw(24) if draw(5) else 25 + draw(168)
            copies = 1 + draw(6)
            duplex = paper != 2 and draw(4) != 0
            # Each copy starts on a fresh sheet. Every job gets a divider.
            cost[ticket] = copies * (pages // 2) - 1 if duplex else -1

        # Within a tray, service recurring jobs in ticket order.
        rotation = trays[0] + trays[1] + trays[2]
        heads.append(rotation[0])
        previous = rotation[-1]
        for ticket in rotation:
            nxt[previous] = ticket
            previous = ticket

        # A rush release runs in submission order. Its last ticket returns
        # to a recurring job on the loaded stock when one is available.
        first = normal_end
        while first < end:
            last = min(end - 1, first + draw(24))
            heads.append(first)
            for ticket in range(first, last):
                nxt[ticket] = ticket + 1
            resume = trays[stock[last]]
            nxt[last] = resume[0] if resume else rotation[0]
            first = last + 1
        base = end

    # Charge both feed-check sheets to the outgoing ticket.
    for ticket, successor in enumerate(nxt):
        if stock[ticket] != stock[successor]:
            cost[ticket] -= 2

    low = horizon // 2
    queries = []
    for i in range(m):
        start = heads[draw(len(heads))] if draw(3) else draw(n)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Dispatch one ticket at a time, including the outgoing stock change."""
    answers = []
    for ticket, steps in queries:
        sheets = 0
        for _ in range(steps):
            sheets += cost[ticket]
            ticket = nxt[ticket]
        answers.append((ticket, sheets))
    return tuple(answers)
