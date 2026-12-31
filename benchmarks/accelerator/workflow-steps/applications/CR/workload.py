"""Preview prerecorded ride displays and sum deviations from the frame budget."""


def generate(seed, n, m, horizon):
    if any(type(v) is not int for v in (seed, n, m, horizon)):
        raise TypeError("all four parameters must be integers")
    if not 1 <= n <= 200000 or not 0 <= m <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("requested display size or playback length is out of range")

    # Each draw advances exactly once, independently of the requested span.
    state = (seed * 104729 + 1729) % 2147483646 + 1

    def draw(span):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * span // 2147483647

    # The archive mixes short status graphics, station sequences and
    # longer animated route maps. A clip normally advances frame by frame.
    sizes = ((75, 226), (300, 601), (1250, 3751))
    nxt = list(range(1, n + 1))
    cost = []
    openings = []
    markers = []
    first = 0
    while first < n:
        minimum, spread = sizes[draw(len(sizes))]
        stop = min(first + minimum + draw(spread), n)
        count = stop - first

        # Frames in a shot share a baseline. Cost is simulated rendering
        # work minus 40000 microseconds, the budget at 25 frames per second.
        while len(cost) < stop:
            baseline = draw(14001) - 7000
            frames = min(8 + draw(44), stop - len(cost))
            for _ in range(frames):
                cost.append(baseline + draw(2401) - 1200)

        openings.append(first)
        if count >= 8:
            # Two alternate titles lead to the same reveal and then a
            # looping animation. The final still is a separate preview.
            titles = 2 + draw(count // 3)
            alternate = first + 1 + draw(titles - 1)
            reveal = first + titles
            loop = reveal + 1 + draw(count // 4)
            poster = stop - 1
            nxt[alternate - 1] = reveal
            nxt[poster - 1] = loop
            nxt[poster] = poster
            cost[first] += 16000
            cost[alternate] += 16000
            cost[reveal] += 24000
            cost[loop] += 10000
            cost[poster] = -30000 + draw(3001)
            openings.append(alternate)
            markers.extend((first, alternate, reveal, loop, poster))
        else:
            # A short final clip can fit a title and a repeating suffix.
            loop = first + draw(count)
            nxt[stop - 1] = loop
            markers.extend((first, loop))
        first = stop

    lower = horizon // 2
    queries = []
    if m:
        start = openings[draw(len(openings))]
        queries.append((start, horizon))
        if m > 1:
            queries.append((start, lower))

    # Some requests repeat a preview, adjust its duration or jump to
    # a named cue. Others start at an arbitrary frame on the scrub bar.
    while len(queries) < m:
        mode = draw(12)
        if mode == 0:
            queries.append(queries[-1])
            continue
        if mode <= 2:
            start = queries[-1][0]
        elif mode <= 6:
            start = markers[draw(len(markers))]
        else:
            start = draw(n)
        steps = lower + draw(horizon - lower + 1)
        queries.append((start, steps))

    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for frame, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[frame]
            frame = nxt[frame]
        append((frame, total))
    return tuple(answers)
