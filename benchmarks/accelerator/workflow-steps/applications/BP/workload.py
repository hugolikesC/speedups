"""Forecast schedule drift on recurring water-meter reading rounds."""


def generate(seed, n, m, horizon):
    """Return the service map, seconds over allowance and shift forecasts."""
    state = 0 if seed is None else seed
    mask = (1 << 64) - 1

    def draw(limit):
        # One integer state update per draw, independent of the requested span.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return state * limit >> 64

    nxt = [0] * n
    cost = [0] * n
    starts = []
    first = 0
    while first < n:
        # Assign compact local meter IDs, then order the stops by walking route.
        size = 60 + draw(181)
        if n - first - size < 40:
            size = n - first
        stops = list(range(first, first + size))
        for i in range(size - 1, 0, -1):
            j = draw(i + 1)
            stops[i], stops[j] = stops[j], stops[i]

        # Some districts also have one or two initial verification streets.
        # Each joins a regular circuit after the new meters are checked.
        streets = []
        if size >= 24 and draw(3):
            longest = min(20, size // 5)
            for _ in range(1 + draw(2)):
                streets.append(2 + draw(longest - 1))
        regular = size - sum(streets)
        pos = 0
        for branch, length in enumerate([regular] + streets):
            starts.append(stops[pos])
            onward = stops[draw(regular)] if branch else stops[0]
            end = pos + length
            while pos < end:
                block_end = min(end, pos + 3 + draw(14))
                # Shared meter banks have shorter walks than separate houses.
                walk = 5 + draw(9) if draw(3) == 0 else 20 + draw(21)
                while pos < block_end:
                    meter = stops[pos]
                    pos += 1
                    nxt[meter] = stops[pos] if pos < end else onward
                    seconds = 15 + draw(16) + walk + draw(10)
                    if branch:
                        seconds += 30 + draw(31)
                    if pos == block_end:
                        seconds += 25 + draw(91)
                    cost[meter] = seconds - 60
        first += size

    low = horizon // 2
    span = horizon - low + 1
    queries = []
    for i in range(m):
        # A scheduled departure or a handover partway through a round.
        start = starts[draw(len(starts))] if draw(3) == 0 else draw(n)
        steps = horizon if i == 0 else low + draw(span)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for meter, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[meter]
            meter = nxt[meter]
        answers.append((meter, seconds))
    return tuple(answers)
