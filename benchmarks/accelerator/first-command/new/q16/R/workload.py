"""Predict the next print ticket and elapsed milliseconds at a job handoff."""


def _job_ms(stock, following, sheets, interval):
    """Charge one run and any stock change needed for its successor."""
    if stock >= 2:
        interval += interval // 2
    elapsed = 3000 + sheets * interval
    if stock != following:
        elapsed += (24000, 32000, 52000, 65000)[following]
    return elapsed


def generate(seed, n, m, horizon):
    """Build press queues, saved interruptions and independent replay requests."""
    modulus = 2**64
    state = seed % modulus

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % modulus
        return state * limit // modulus

    # Ticket numbers come from intake, independently of production order.
    tickets = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        tickets[i], tickets[j] = tickets[j], tickets[i]

    nxt = [0] * n
    cost = [0] * n
    starts = []
    urgent = []
    offset = 0
    while offset < n:
        size = min(n - offset, 24 + draw(65) + draw(145))
        interval = 60000 // (60, 80, 100, 120, 150)[draw(5)]

        # Clear the initial backlog once, then repeat the standing orders.
        normal = size - size * (5 + draw(26)) // 100
        backlog = draw(1 + normal * 3 // 4)
        links = list(range(1, size + 1))
        links[normal - 1] = backlog
        starts.append(tickets[offset])
        if backlog:
            starts.append(tickets[offset + backlog])

        # Each rush bundle ends at the saved ticket it interrupted. An
        # interruption can itself be interrupted by a later rush bundle.
        cursor = normal
        while cursor < size:
            urgent.append(tickets[offset + cursor])
            end = min(size, cursor + 1 + draw(6))
            links[end - 1] = draw(cursor)
            cursor = end

        # Nearby tickets often use the same tray. The four stocks are
        # plain paper, coloured paper, card and adhesive label sheets.
        stocks = []
        for i in range(size):
            if i == 0 or draw(10) < 4:
                paper = (0, 0, 0, 0, 0, 1, 1, 2, 2, 3)[draw(10)]
            stocks.append(paper)

        for i, following in enumerate(links):
            ticket = tickets[offset + i]
            nxt[ticket] = tickets[offset + following]
            pages = (1, 2, 4, 6, 8, 12, 16)[draw(7)]
            copies = (1, 2, 5, 10, 15, 20, 25)[draw(7)]
            cost[ticket] = _job_ms(stocks[i], stocks[following], pages * copies, interval)
        offset += size

    requests = []
    minimum = horizon // 2
    for i in range(m):
        source = draw(10)
        if source < 3:
            ticket = starts[draw(len(starts))]
        elif source < 6 and urgent:
            ticket = urgent[draw(len(urgent))]
        else:
            ticket = draw(n)
        # Even a single permissible duration uses one draw after query zero.
        count = horizon if i == 0 else minimum + draw(horizon - minimum + 1)
        requests.append((ticket, count))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    """Run each short sequence from its saved ticket with a fresh counter."""
    result = []
    for ticket, count in queries:
        elapsed = 0
        for _ in range(count):
            elapsed += cost[ticket]
            ticket = nxt[ticket]
        result.append((ticket, elapsed))
    return tuple(result)
