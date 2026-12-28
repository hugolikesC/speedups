"""Fixed record streams, pure programs and independent reference calculations."""
from heapq import heappop, heappush
from random import Random

SIZES = dict(calendar=2048, sensor=1536, rolling=1536, routing=768, reroute=768, stencil=2048)


def calendar(table, attach):
    def openings(roster, busy):
        free = roster & ~busy
        starts = free & (free >> 1) & (free >> 2)
        first = (starts & -starts).bit_length() - 1 if starts else None
        return starts.bit_count(), first

    calculate = attach(openings)

    def read(r):
        roster = r[2] | r[3] if r[0] else r[1]
        return calculate(roster, r[4])

    return read


def sensor(series, attach):
    def summary(instrument, start, length):
        values = sorted(series[instrument][start:start + length])
        return sum(values) // length, values[(95 * length - 1) // 100], values[-1]

    calculate = attach(summary)

    def read(r):
        return calculate(r[1 + r[0]], r[3], r[4])

    return read


def routing(graph, attach):
    def travel(start, goal):
        best = [10**9] * len(graph)
        best[start] = 0
        queue = [(0, start)]
        while queue:
            bound, u = heappop(queue)
            if u == goal:
                return bound
            if best[u] != bound:
                continue
            for v, cost in graph[u]:
                path = bound + cost
                if path < best[v]:
                    best[v] = path
                    heappush(queue, (path, v))
        return None

    calculate = attach(travel)

    def read(r):
        return calculate(r[1 + r[0]], r[4])

    return read


def stencil(table, attach):
    def blur(a, b, c, d, e, f, g, h, i):
        return (a + c + g + i + 2 * (b + d + f + h) + 4 * e + 8) // 16

    calculate = attach(blur)

    def read(r):
        return calculate(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8])

    return read


BIND = dict(calendar=calendar, sensor=sensor, rolling=sensor,
            routing=routing, reroute=routing, stencil=stencil)


def generate(name, seed, *, small=False):
    """A row is (event ID, payload). Only payload reaches the cached step."""
    rng = Random(seed)
    pick = rng.randrange
    n = 144 if small else SIZES[name]
    catalog = ()
    if name == "calendar":
        staff = tuple(rng.getrandbits(20) for _ in range(6))
        busy = tuple(rng.getrandbits(20) & rng.getrandbits(20) for _ in range(3))

        def row(i):
            active = staff[pick(6)]
            whole, split = active, rng.getrandbits(20)
            if i % 2:
                whole, split = split, whole
            return i % 2, whole, split & 1023, split & ~1023, busy[pick(3)]

    elif name in ("sensor", "rolling"):
        catalog = tuple(tuple(900 + pick(250) for _ in range(7*96)) for _ in range(24))
        base = pick(288)

        def row(i):
            select = pick(2)
            instruments = [pick(24), pick(24)]
            if name == "sensor":
                instruments[select] = pick(4)
                start = 96 * pick(3)
            else:
                instruments[select] = i % 12
                start = base + i // 12
            return select, *instruments, start, 48 * (1 + pick(2))

    elif name in ("routing", "reroute"):
        # Directed edges between adjacent grid sites, independently priced.
        catalog = tuple(tuple((v, 4 + pick(26)) for v in range(40)
                              if abs(u//8 - v//8) + abs(u%8 - v%8) == 1)
                        for u in range(40))

        def row(i):
            source = i % (3 if name == "reroute" else 2)
            origins = [pick(40) for _ in range(3)]
            origins[source] = pick(6)
            return source, *origins, 23 + 8 * pick(3)

    elif name == "stencil":
        tile = [pick(256) for _ in range(48)]

        def row(i):
            y, x = divmod(i % 48, 8)
            return tuple(tile[((y + dy) % 6) * 8 + (x + dx) % 8]
                         for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    else:
        raise ValueError(name)
    return catalog, tuple((i, row(i)) for i in range(n))


def all_routes(graph):
    """Oracle via all-pairs dynamic programming, separate from the timed search."""
    n = len(graph)
    distance = [[10**9] * n for _ in graph]
    for u, edges in enumerate(graph):
        distance[u][u] = 0
        for v, cost in edges:
            distance[u][v] = cost
    for k in range(n):
        for d in distance:
            for v in range(n):
                d[v] = min(d[v], d[k] + distance[k][v])
    return distance


def oracle(name, catalog, events):
    if name in ("routing", "reroute"):
        routes = all_routes(catalog)
    results = []
    for event, r in events:
        if name == "calendar":
            split, full, early, late, busy = r
            mask = early + late if split else full
            valid = [i for i in range(18) if ((mask & ~busy) >> i) & 7 == 7]
            answer = len(valid), valid[0] if valid else None
        elif name in ("sensor", "rolling"):
            use_backup, primary, backup, start, n = r
            readings = catalog[backup if use_backup else primary][start:start + n]
            rank = (95 * n + 99) // 100
            answer = sum(readings)//n, sorted(readings, reverse=True)[n-rank], max(readings)
        elif name in ("routing", "reroute"):
            choice, primary, fallback, backup, goal = r
            answer = routes[(primary, fallback, backup)[choice]][goal]
        elif name == "stencil":
            weights = (1, 2, 1, 2, 4, 2, 1, 2, 1)
            answer = (sum(x*w for x, w in zip(r, weights, strict=True)) + 8) >> 4
        else:
            raise ValueError(name)
        results.append((event, answer))
    return results
