"""Check the next cinema billboard card and drift from a ten-second schedule."""


def generate(seed, n, m, horizon):
    """Build independent venue playlists and requests for complete card plays."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("outside the supported playlist or request range")

    # One fixed integer recurrence. Every draw advances once, even when
    # the requested interval has only one possible value.
    state = seed & ((1 << 64) - 1)

    def draw(width):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * width) >> 64

    nxt, cost, launches = [], [], []
    posters = (6, 8, 8, 9, 10, 10, 12)
    teasers = (12, 15, 15, 18, 20)
    local_ads = (6, 8, 10, 12, 15)
    welcomes = (4, 5, 6, 8)

    def card(menu):
        # A fade occupies zero through twelve additional frames at 25 fps.
        duration = menu[draw(len(menu))] * 1000 + 40 * draw(13)
        nxt.append(len(nxt) + 1)
        cost.append(duration - 10000)

    def lead(length, menu, destination):
        first = len(nxt)
        launches.append(first)
        for _ in range(min(length, n - first)):
            card(menu)
        nxt[-1] = destination
        return first

    while len(nxt) < n:
        # Some venues have a longer festival programme.
        first = len(nxt)
        launches.append(first)
        count = 40 + draw(81) if draw(8) == 0 else 8 + draw(29)
        count = min(count, n - first)
        spacing = 4 + draw(5)
        phase = draw(spacing)
        for slot in range(count):
            card(teasers if (slot + phase) % spacing == 0 else posters)
        nxt[-1] = first

        if len(nxt) < n and draw(5) != 0:
            # Distinct entrance screens can share a local sponsor break
            # before joining the same repeating sequence at a booked card.
            common = lead(1 + draw(5), local_ads, first + draw(count))
            for _ in range(1 + draw(4)):
                if len(nxt) == n:
                    break
                lead(1 + draw(4), welcomes, common)

    low = horizon // 2
    queries = []
    for i in range(m):
        # A restart begins at a programme head. A resumed display may
        # be anywhere, including partway through a welcome sequence.
        start = launches[draw(len(launches))] if draw(5) < 3 else draw(n)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Play each requested card and charge its signed duration difference."""
    replies = []
    append = replies.append
    for state, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[state]
            state = nxt[state]
        append((state, drift))
    return tuple(replies)
