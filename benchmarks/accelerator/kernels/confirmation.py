"""Separate score functions and post-lock input generation for confirmation."""
from random import Random
from engines import Job, MODES

PROFILES = ("tiny", "burst", "overflow", "moving", "volatile")
ROUTES = ("bay", "creek", "hills", "island", "park", "plain", "ridge", "valley")


def duration(x):
    """Trip duration in seconds from a packed service record."""
    distance, stops = divmod(x % 12000, 23)
    return 13*distance + 42*stops + (150 if distance > 390 else 0)


def minutes(seconds):
    return (seconds+59)//60


def exchange(x, read):
    """A conditional transfer with a wait and an optional alternate route."""
    eta = (x//7) % 127
    if not x % 13:
        return eta
    route = x % 8
    next_leg = read(ROUTES[route])
    if eta+read("walk") > next_leg:
        reroute = read(ROUTES[(route+3) % 8]) + read("connection")
        if reroute >= eta+read("walk"):
            return min(reroute, next_leg+read("period"))
        return next_leg+read("period")
    return next_leg


def interval(x):
    return (x+4)//5


def margin(x):
    """Net sale margin from a fulfillment offer including stepped shipping."""
    revenue = (x//1800) % 2000
    cost = x % 1800
    delivery = 125 if cost < 500 else 75 if cost < 1100 else 0
    return revenue - cost - delivery


def band(x):
    return max(-4, min(8, x//145))


def priority(x, read):
    """How late is a job relative to a moving dispatch deadline?"""
    slack = x % 105 - read("queue")
    if slack < 0:
        return read("rush") - slack
    lane = read(ROUTES[(x//105) % 8])
    if lane > read("limit"):
        lane = (lane + read("fallback"))//2
    return lane - slack


def urgency(x):
    return (x+2)//6 if x > 0 else x//18


def parameters(index):
    if index == 0:
        return duration, minutes, None
    if index == 2:
        return margin, band, None
    if index == 1:
        state = dict(zip(ROUTES, (24, 83, 105, 72, 62, 106, 48, 113)))
        return exchange, interval, dict(state, walk=5, connection=7, period=70)
    state = dict(zip(ROUTES, (17, 23, 18, 11, 40, 32, 16, 10)))
    return priority, urgency, dict(state, queue=16, rush=59, limit=24, fallback=17)


def series(seed, index, kind):
    score, post, initial = parameters(index)
    rng = Random(31*seed + 7*index + kind)
    # Non-overlapping ID ranges, even between the new applications.
    start = 1000000000 + 100000000*index
    keys = rng.sample(range(start, start+75000000), 4096)
    mode, profile = MODES[index], PROFILES[kind]
    lengths = ((12, 27, 11, 16), (144, 235, 140, 167, 180, 190, 230, 170, 152, 239, 172, 147),
               (100, 144, 80, 132, 170, 130, 95, 115, 83, 95),
               (377, 342, 391, 330, 264, 391, 348, 376, 333),
               (195, 207, 260, 171, 233, 187, 148, 189, 229, 192))[kind]
    cap = (16, 256, (0, 1, 24, 47)[index], 512, 64)[kind]
    k = None
    if index >= 2:
        k = ((11, 13, 6, 1, 61) if index == 2 else (2, 36, 80, 19, 1))[kind]
    items, frames = (), []
    for j, n in enumerate(lengths):
        if profile == "tiny":
            items = tuple(keys[rng.randrange(48)] for _ in range(n))
        elif profile == "burst":
            if j in (4, 5, 6, 7):
                items = tuple(keys[j*256:j*256+n])
            else:
                at = 50 if j > 7 else 0
                items = tuple(keys[at+rng.randrange(31)] for _ in range(n))
        elif profile == "overflow":
            width = max(11, cap+2)
            items = tuple(keys[(3*j+i) % width] for i in range(n))
        elif profile == "moving":
            offset = j*4
            window = keys[offset:offset+n]
            for _ in range(9):
                window[rng.randrange(n)] = window[rng.randrange(n)]
            items = tuple(window)
        else:
            items = tuple(keys[j*300:j*300+n])
        changes = {}
        if initial is not None and j:
            if profile == "volatile" or (profile == "burst" and j in (4, 8)):
                changes = {name: rng.randrange(7, 115) for name in initial}
            elif profile == "overflow":
                changes["walk" if index == 1 else "limit"] = 36 if j%2 else 3
            elif j % 3 == 1:
                changes[ROUTES[j % 8]] = rng.randrange(8, 113)
            elif j % 3 == 2:
                name = "connection" if index == 1 else "rush"
                changes[name] = initial[name]
        frames.append((items, changes))
    return Job(f"{mode}/{profile}/{seed}", score, post, initial, k, cap, tuple(frames))


def jobs(seeds):
    for seed in seeds:
        for i in range(len(MODES)):
            for j in range(len(PROFILES)):
                yield series(seed, i, j)
