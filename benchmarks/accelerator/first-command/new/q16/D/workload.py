"""Preview cleaning tasks in independent convention hall wings."""


def _round(blocks, width):
    """Number floor blocks by row and visit adjacent rows in opposite directions."""
    route = [0]
    for row, first in enumerate(range(1, blocks + 1, width)):
        stop = min(first + width, blocks + 1)
        if row % 2:
            route.extend(range(stop - 1, first - 1, -1))
        else:
            route.extend(range(first, stop))
    return route


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    nxt = [0] * n
    cost = [0] * n
    launches = []
    base = 0
    while base < n:
        size = min(n - base, 32 + draw(156))
        if n - base - size < 24:
            size = n - base
        rooms = size * (12 + draw(19)) // 100
        blocks = size - rooms - 1
        width = 4 + draw(9)
        pace = 7 + draw(10)
        launches.append(base)

        # The supply closet is immediately left of the first floor block.
        route = _round(blocks, width)
        for here, there in zip(route, route[1:] + [0]):
            r, c = divmod(here - 1, width) if here else (0, -1)
            nr, nc = divmod(there - 1, width) if there else (0, -1)
            if here == 0:
                work = 75 + draw(106)
            else:
                work = 25 + draw(41)
                if c == 0:
                    work += 45 + draw(76)
            nxt[base + here] = base + there
            cost[base + here] = work + pace * (abs(nr - r) + abs(nc - c))

        # A corridor of meeting rooms needs one reset before regular rounds.
        first = base + blocks + 1
        while first < base + size:
            stop = min(first + 2 + draw(8), base + size)
            launches.append(first)
            for room in range(first, stop):
                nxt[room] = base if room == stop - 1 else room + 1
                cost[room] = 180 + draw(361) + (3 if room == stop - 1 else 1) * pace
            first = stop
        base += size

    starts = [launches[draw(len(launches))] if draw(5) < 3 else draw(n)
              for _ in range(m)]
    low = horizon // 2
    queries = tuple((start, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, start in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for station, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[station]
            station = nxt[station]
        answers.append((station, seconds))
    return tuple(answers)
