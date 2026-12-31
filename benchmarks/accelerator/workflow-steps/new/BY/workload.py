"""Signal lamp charge during playback of miniature railway display scenes."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid library size, preview count or horizon")
    mask = (1 << 64) - 1
    state = seed & mask

    def choose(count):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * count) >> 64

    nxt = [0] * n
    cost = [0] * n
    departures = []
    previews = []
    base = 0
    while base < n:
        room = n - base
        size = min(room, 16 + choose(113))
        if room - size < 3:
            size = room
        heads = 3 + choose(6)
        red = 2 + choose(3)
        amber = 3 + choose(4)
        green = 4 + choose(4)
        idle = heads * red
        if size < 3:
            # A parked display, optionally preceded by an amber lamp check.
            cost[0] = idle * 1000
            if size == 2:
                cost[1] = heads * amber * 500
            break

        # The cue editor stores one row per departure in three banks.
        # A display progresses across banks and wraps to the next departure.
        runs = max(1, size // 4)
        for i in range(runs):
            go = base + i
            caution = go + runs
            stop = caution + runs
            departures.append(go)
            nxt[go] = caution
            nxt[caution] = stop
            nxt[stop] = base + (i + 1) % runs

            # One or two model heads change colour. Each charge is current
            # in milliamperes times cue duration in milliseconds.
            active = 1 + choose(2)
            background = (heads - active) * red
            cost[go] = (background + active * green) * 250 * (8 + choose(17))
            cost[caution] = (background + active * amber) * 250 * (3 + choose(6))
            cost[stop] = idle * 250 * (4 + choose(13))

        # An operator can start with a red hold at any departure. Additional
        # colour checks feed that hold and are skipped on subsequent laps.
        for j in range(size - 3 * runs):
            cue = base + 3 * runs + j
            previews.append(cue)
            if j < runs:
                nxt[cue] = base + j
                cost[cue] = idle * 250 * (6 + choose(19))
            else:
                nxt[cue] = cue - runs
                current = (amber, green, red)[(j // runs - 1) % 3]
                cost[cue] = heads * current * 500
        base += size

    requests = []
    floor = horizon // 2
    for i in range(m):
        mode = choose(10)
        if mode < 4 and departures:
            start = departures[choose(len(departures))]
        elif mode < 7 and previews:
            start = previews[choose(len(previews))]
        else:
            start = choose(n)
        # The number of draws per request is independent of the horizon.
        steps = horizon if i == 0 else floor + choose(horizon - floor + 1)
        requests.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for cue, steps in queries:
        charge = 0
        for _ in range(steps):
            charge += cost[cue]
            cue = nxt[cue]
        append((cue, charge))
    return tuple(answers)
