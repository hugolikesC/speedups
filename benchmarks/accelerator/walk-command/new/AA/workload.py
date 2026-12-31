"""Estimate lighting energy relative to a community theater's rehearsal budget."""


def generate(seed, n, m, horizon):
    """Build cue books, signed watt-seconds and ordered playback requests."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported cue count, request count or horizon")

    mask = (1 << 64) - 1
    state = (0 if seed is None else seed) & mask

    def draw(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * width) >> 64

    nxt = [0] * n
    cost = [0] * n
    books = []
    base = 0
    while base < n:
        size = min(n - base, 32 + draw(72) + draw(93))
        main = size - size // (5 + draw(6))
        slots = list(range(base, base + size))
        # Relocated console slots reflect cues inserted during rehearsals.
        for _ in range(size // 12):
            a, b = draw(size), draw(size)
            slots[a], slots[b] = slots[b], slots[a]

        watts = (8 + draw(17)) * (80 + 10 * draw(8))
        budget = watts * (35 + draw(16)) // 100
        marks = []
        scene = 0
        for i in range(main):
            cue = slots[i]
            if i == scene:
                marks.append(cue)
                scene = i + 6 + draw(15)
                wash = 25 + draw(51)
                # A short dark transition before the new scene.
                level, seconds = draw(9), 2 + draw(5)
            else:
                level, seconds = wash + draw(31) - 15, 8 + draw(68)
            cost[cue] = (watts * level // 100 - budget) * seconds
            if i + 1 < main:
                nxt[cue] = slots[i + 1]

        last = slots[main - 1]
        mode = draw(10)
        if mode < 5:
            nxt[last] = last
        elif mode < 8:
            # Repeat the closing light sequence during curtain calls.
            nxt[last] = slots[max(0, main - 2 - draw(7))]
        else:
            # A rehearsal file can repeat from a saved scene mark.
            nxt[last] = marks[draw(len(marks))]
        if nxt[last] == last:
            # House lights bill a minute at a time until playback stops.
            cost[last] = (watts * (62 + draw(24)) // 100 - budget) * 60

        # Alternate pickups can reuse a previous pickup or a full scene.
        first = main
        while first < size:
            stop = min(size, first + 1 + draw(4))
            target = marks[draw(len(marks))]
            marks.append(slots[first])
            for j in range(first, stop):
                cue = slots[j]
                level = 55 + draw(26) if j == first else 10 + draw(36)
                cost[cue] = (watts * level // 100 - budget) * (3 + draw(11))
                nxt[cue] = slots[j + 1] if j + 1 < stop else target
            first = stop
        books.append((base, size, marks))
        base += size

    # Choose every launch before drawing any playback lengths.
    starts = []
    for i in range(m):
        if i == 0 or draw(5) == 0:
            base, size, marks = books[draw(len(books))]
            launch = marks[0]
        else:
            pick = draw(10)
            if pick < 6:
                launch = marks[draw(len(marks))]
            elif pick < 9:
                launch = base + draw(size)
            # Otherwise check the last launch again.
        starts.append(launch)

    low = horizon // 2
    queries = tuple(
        (launch, horizon if i == 0 else low + draw(horizon - low + 1))
        for i, launch in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Play each cue literally, charging it before following its next link."""
    replies = []
    append = replies.append
    for cue, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[cue]
            cue = nxt[cue]
        append((cue, total))
    return tuple(replies)
