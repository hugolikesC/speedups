"""Estimate the net data demand of a film preview carousel."""


def generate(seed, n, m, horizon):
    if any(type(x) is not int for x in (seed, n, m, horizon)):
        raise TypeError("integer parameters required")
    if not 1 <= n <= 200000 or not 0 <= m <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("catalogue size or preview request out of range")

    # Use integer scaling so even an enormous playback limit takes one
    # draw and never changes the sequence of later entry-card choices.
    state = (seed * 2654435761 + 1013904223) & 0xffffffff

    def draw(width):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * width) >> 32

    # Slot IDs follow import order. Editors arrange clips independently.
    cards = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        cards[i], cards[j] = cards[j], cards[i]

    # Each play uses a clip and a small artwork/caption payload. Compare
    # their combined KiB with the allowance during that clip's runtime.
    durations = (8, 12, 15, 18, 20, 24, 30, 45)
    profiles = (350, 460, 575, 700, 825, 970)
    cost = []
    for _ in range(n):
        seconds = durations[draw(len(durations))]
        rate = profiles[draw(len(profiles))] + draw(31)
        extras = 32 + draw(64)
        cost.append(seconds * (rate - 640) + extras)

    # Each catalogue has a repeating featured shelf. A collection either
    # loops locally or hands off to an earlier shelf in the same catalogue.
    nxt = [0] * n
    shelves = []
    featured = []
    cursor = 0
    while cursor < n:
        stop = min(n, cursor + 40 + draw(360))
        home = cursor
        home_width = min(stop - cursor, 4 + draw(21))
        first_shelf = len(shelves)
        featured.append((home, home_width))
        while cursor < stop:
            if cursor == home:
                width, destination = home_width, home
            else:
                width = min(stop - cursor, 3 + draw(15))
                kind = draw(10)
                if kind == 0:
                    destination = cursor
                elif kind <= 4:
                    destination = home + draw(home_width)
                else:
                    earlier = first_shelf + draw(len(shelves) - first_shelf)
                    destination = shelves[earlier][0]
            shelves.append((cursor, width))
            last = cursor + width - 1
            for pos in range(cursor, last):
                nxt[cards[pos]] = cards[pos + 1]
            nxt[cards[last]] = cards[destination]
            cursor = last + 1

    # Compare nearby entry cards at a common playback limit, sometimes
    # repeating the first card as a control. No query walk is run here.
    queries = []
    lower = horizon // 2
    while len(queries) < m:
        menu = featured if draw(5) < 2 else shelves
        first, width = menu[draw(len(menu))]
        offset = draw(width)
        count = min(2 + draw(6), width, m - len(queries))
        start = len(queries)
        steps = horizon if start == 0 else lower + draw(horizon - lower + 1)
        for j in range(count):
            card = cards[first + (offset + j) % width]
            queries.append((card, steps))
        if len(queries) < m and draw(6) == 0:
            queries.append(queries[start])

    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Return the next card and signed excess KiB after each preview run."""
    replies = []
    append = replies.append
    for card, steps in queries:
        excess = 0
        for _ in range(steps):
            excess += cost[card]
            card = nxt[card]
        append((card, excess))
    return tuple(replies)
