"""Resume positions and elapsed display time for published photo carousels."""


def generate(seed, n, m, horizon):
    """Build albums, shared story entrances and a batch of playback requests."""
    state = 1 + seed % 2147483646

    def pick(limit):
        # A fixed integer recurrence consumes one draw even for a unit range.
        nonlocal state
        state = 48271 * state % 2147483647
        return state * limit // 2147483647

    # Within each run the next photograph follows in publication order.
    # The final photograph of every run has its own explicit destination.
    nxt = list(range(1, n + 1))
    cost = [0] * n
    covers = []
    entrances = []
    base = 0
    while base < n:
        count = 24 + pick(72) + pick(48)
        if pick(10) == 0:
            count += 120 + pick(400)
        end = min(n, base + count)
        cadence = 3500 + 500 * pick(7)
        for photo in range(base, end):
            # Captioned photographs need a longer hold.
            cost[photo] = cadence + (3000 if pick(7) == 0 else 0)

        covers.append(base)
        cost[base] = cadence + 1500
        highlights = max(1, (end - base) * (4 + pick(4)) // 10)
        cursor = base + highlights
        nxt[cursor - 1] = base

        while cursor < end:
            # Each story ends on a related photograph in the repeating reel.
            story = cursor
            entrances.append(story)
            cost[story] = cadence + 1000
            cursor = min(end, story + 2 + pick(11))
            nxt[cursor - 1] = base + pick(highlights)

            # Different previews lead into the same part of this story.
            join = story + pick(min(3, cursor - story))
            for _ in range(1 + pick(3)):
                if cursor == end:
                    break
                entrances.append(cursor)
                cost[cursor] = 2000 + 500 * pick(5)
                cursor = min(end, cursor + 1 + pick(4))
                nxt[cursor - 1] = join
        base = end

    if not entrances:
        entrances = covers
    low = horizon // 2
    span = horizon - low + 1
    queries = []
    for index in range(m):
        kind = pick(10)
        if kind < 3:
            start = covers[pick(len(covers))]
        elif kind < 7:
            start = entrances[pick(len(entrances))]
        else:
            start = pick(n)
        steps = horizon if index == 0 else low + pick(span)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for photo, steps in queries:
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[photo]
            photo = nxt[photo]
        append((photo, elapsed))
    return tuple(answers)
