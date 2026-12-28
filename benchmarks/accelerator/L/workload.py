"""Rank independent transfer options on a model railway loop."""

from heapq import heappush, heapreplace
from itertools import accumulate
from random import Random


# A class is indexed by car count minus one.
_PACE = (1, 1, 2, 3)
_TRACK = tuple((f"limit_{i}", f"run_{i}", f"wait_{i}") for i in range(31))
_DOCK = tuple(f"dock_{i}" for i in range(31))
_BARRIER = 31 * (3 * 12 + 36) + 1
_OFF = -(_BARRIER + 60 + 5)


def label():
    return "Model train transfer board"


def k():
    return 8


def post(value):
    """Completed five-tick bands of remaining time, rounding down."""
    return value // 5


def score(item, read):
    """Return the spare ticks on the better of the two routes."""
    target = item & 31
    origin = (item >> 5) & 31
    profile = (item >> 10) & 3
    budget = item >> 12
    if origin == target:
        return budget - read(_DOCK[target])

    n = read("stops")
    pace = _PACE[profile]
    # Each track is symmetric. Try the arc with fewer tracks first.
    a, b = origin, target
    span = (b - a) % n
    if span > n // 2:
        a, b = b, a
        span = n - span

    best = _BARRIER
    for start, length in ((a, span), (b, n - span)):
        if length * pace >= best:
            continue
        cost = 0
        for j in range(start, start + length):
            limit, run, wait = _TRACK[j % n]
            if read(limit) <= profile:
                break
            cost += pace * read(run) + read(wait)
            if cost >= best:
                break
        else:
            best = cost
    if best == _BARRIER:
        return _OFF
    return budget - read(_DOCK[target]) - best


def special(payload):
    """Share route calculations across different requests in a single job."""
    initial, frames = payload
    state = dict(initial)
    n = state["stops"]
    edge = {name: i for i in range(n) for name in _TRACK[i]}
    dirty = dict.fromkeys(range(n))
    weights = [[0] * n for _ in _PACE]
    prefixes = [None] * len(_PACE)
    size = k()
    answers = []

    for changes, items in frames:
        for name, value in changes:
            if state[name] != value:
                state[name] = value
                i = edge.get(name)
                if i is not None:
                    dirty[i] = None

        # Commit the whole frame before checking for effective changes.
        for i in dirty:
            limit, run, wait = _TRACK[i]
            capacity, ticks, delay = state[limit], state[run], state[wait]
            for profile, pace in enumerate(_PACE):
                cost = pace * ticks + delay if profile < capacity else _BARRIER
                row = weights[profile]
                if cost != row[i]:
                    row[i] = cost
                    prefixes[profile] = None
        dirty.clear()

        winners = []
        minimum = _OFF
        packed_minimum = 0
        for pos, item in enumerate(items):
            if item < packed_minimum:
                continue
            target = item & 31
            available = (item >> 12) - state[_DOCK[target]]
            if available < minimum:
                continue

            profile = (item >> 10) & 3
            prefix = prefixes[profile]
            if prefix is None:
                prefix = tuple(accumulate(weights[profile], initial=0))
                prefixes[profile] = prefix
            inside = abs(prefix[(item >> 5) & 31] - prefix[target])
            outside = prefix[-1] - inside
            cost = inside if inside < outside else outside
            margin = _OFF if cost >= _BARRIER else available - cost
            if margin < minimum:
                continue

            entry = (post(margin), -pos)
            if len(winners) < size:
                heappush(winners, entry)
                if len(winners) < size:
                    continue
            else:
                heapreplace(winners, entry)
            # A later position must reach the next band to displace the root.
            minimum = 5 * (winners[0][0] + 1)
            packed_minimum = minimum << 12

        answers.append(tuple(-p for _, p in sorted(winners, reverse=True)))
    return tuple(answers)


def _route(rng, n, local):
    origin = rng.randrange(n)
    if local:
        offset = rng.choice((-1, 1)) * rng.randint(1, 6)
    else:
        offset = rng.randrange(1, n)
    target = (origin + offset) % n
    profile = rng.choice((0, 0, 1, 1, 2, 3))
    return (profile << 10) | (origin << 5) | target


def _stream(rng, n, busy):
    limits = (0, 1, 2, 3, 4, 4, 4) if busy else (2, 3, 4, 4, 4, 4, 4, 4)
    max_wait = 30 if busy else 6
    max_dock = 45 if busy else 12
    initial = [("stops", n)]
    for i in range(n):
        limit, run, wait = _TRACK[i]
        initial.extend((
            (limit, rng.choice(limits)), (run, rng.randint(2, 9)),
            (wait, rng.randint(0, max_wait)), (_DOCK[i], rng.randint(0, max_dock)),
        ))

    services = () if busy else tuple(_route(rng, n, False) for _ in range(48))
    frames = []
    for _ in range(28):
        changes = []
        if busy:
            counts = (n // 2, n // 5, 3 * n // 4, n // 2)
        else:
            counts = (int(rng.randrange(6) == 0), int(rng.randrange(8) == 0),
                      rng.randrange(3), rng.randrange(3))
        for i in rng.sample(range(n), counts[0]):
            changes.append((_TRACK[i][0], rng.choice(limits)))
        for i in rng.sample(range(n), counts[1]):
            changes.append((_TRACK[i][1], rng.randint(2, 9)))
        for i in rng.sample(range(n), counts[2]):
            changes.append((_TRACK[i][2], rng.randint(0, max_wait)))
        for i in rng.sample(range(n), counts[3]):
            changes.append((_DOCK[i], rng.randint(0, max_dock)))

        items = []
        for _ in range(rng.randint(150, 204)):
            if items and rng.randrange(25) == 0:
                items.append(rng.choice(items))
                continue
            if busy:
                route = _route(rng, n, True)
                budget = rng.randint(25, 175)
            else:
                if rng.randrange(4):
                    route = rng.choice(services)
                else:
                    route = _route(rng, n, False)
                budget = rng.randint(10, 250)
            items.append((budget << 12) | route)
        if busy:
            # Proposals arrive from a departure list sorted by deadline.
            items.sort(key=lambda item: item >> 12)
        frames.append((tuple(changes), tuple(items)))
    return tuple(initial), tuple(frames)


def cases(seed):
    rng = Random(seed)
    n = rng.randint(22, 28)
    return {"ordinary": _stream(rng, n, False), "adverse": _stream(rng, n, True)}
