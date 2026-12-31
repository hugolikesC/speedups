"""Elapsed controller microseconds for reusable carriers on sorting conveyors."""


def generate(seed, n, m, horizon):
    """Build a fixed routing plan, then select replay requests."""
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    nxt = [0] * n
    cost = [0] * n
    loaders = []
    spurs = []
    ejectors = []
    base = 0
    while base < n:
        # Independent controllers have different line lengths and speeds.
        # Keep the last few addresses on the same controller.
        width = 64 + pick(97) + pick(193)
        if n - base < width + 30:
            width = n - base
        addresses = list(range(base, base + width))
        for j in range(width - 1, 0, -1):
            other = pick(j + 1)
            addresses[j], addresses[other] = addresses[other], addresses[j]

        pitch = 250 + pick(301)
        pulse = 42 + pick(45)
        reset = 105 + pick(76)
        regular = width if width < 12 else max(5, width * (40 + pick(21)) // 100)
        gate = (regular - 1) // 2
        loaders.append(addresses[0])
        ejectors.append(addresses[gate])
        # The ordinary cycle carries a parcel out and returns the empty
        # carrier to the loader. Narrow controllers bundle adjacent actions.
        for j in range(regular):
            here = addresses[j]
            nxt[here] = addresses[0 if j + 1 == regular else j + 1]
            if j == gate:
                duration = pulse
            elif j == gate + 1:
                duration = reset
            elif j == 0:
                duration = 90 + pick(61)
            else:
                duration = pitch + pick(41) - 20
            cost[here] = duration * 1000

        if regular < width:
            # One auxiliary return belt merges into the normal return.
            # Its addresses below are listed from downstream to upstream.
            collector = (width - regular) * (20 + pick(21)) // 100
            merge = addresses[gate + 2 + pick(regular - gate - 2)]
            cursor = regular
            for _ in range(collector):
                here = addresses[cursor]
                nxt[here] = merge
                cost[here] = (pitch + 20 + pick(51)) * 1000
                merge = here
                cursor += 1

            # A preassigned alternate chute has approach, fire and reset
            # phases. Different chutes share portions of the return belt.
            while cursor < width:
                length = 3 + pick(5) + pick(7)
                if width - cursor < length + 3:
                    length = width - cursor
                end = cursor + length
                spurs.append(addresses[cursor])
                for j in range(cursor, end - 2):
                    here = addresses[j]
                    nxt[here] = addresses[j + 1]
                    cost[here] = (pitch + pick(81) - 40) * 1000
                fire, retract = addresses[end - 2], addresses[end - 1]
                ejectors.append(fire)
                nxt[fire] = retract
                cost[fire] = (pulse + pick(17) - 8) * 1000
                target = collector - 1 if cursor == regular + collector else pick(collector)
                nxt[retract] = addresses[regular + target]
                cost[retract] = (reset + pick(25) - 12) * 1000
                cursor = end
        base += width

    # The set of observed checkpoint addresses is independent of duration.
    alternate = spurs or loaders
    starts = []
    for _ in range(m):
        kind = pick(10)
        if kind < 4:
            start = loaders[pick(len(loaders))]
        elif kind < 7:
            start = alternate[pick(len(alternate))]
        elif kind < 9:
            start = ejectors[pick(len(ejectors))]
        else:
            start = pick(n)
        starts.append(start)

    low = horizon // 2
    span = horizon - low + 1
    queries = tuple((start, horizon if i == 0 else low + pick(span))
                    for i, start in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Replay each requested number of completed actions in order."""
    replies = []
    append = replies.append
    for position, steps in queries:
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[position]
            position = nxt[position]
        append((position, elapsed))
    return tuple(replies)
