"""Track a commissioning tote through linked conveyor zones."""


class _Stream:
    """A local integer sequence with a specified 64-bit recurrence."""

    __slots__ = ("word",)

    def __init__(self, seed):
        self.word = seed & ((1 << 64) - 1)

    def below(self, limit):
        self.word = (2862933555777941757 * self.word + 3037000493) & ((1 << 64) - 1)
        return (self.word * limit) >> 64


def _equipment(seed, n):
    draw = _Stream(3 * seed)
    nxt = [0] * n
    cost = [0] * n
    inlets, readers = [], []

    def belt(start, length, receiver):
        # Controller addresses can run in either direction along a belt.
        zones = range(start, start + length)
        if draw.below(2):
            zones = zones[::-1]
        transit = 749 + draw.below(103)
        for i, zone in enumerate(zones):
            cost[zone] = transit + draw.below(25) - 12 - 800
            if i:
                nxt[zones[i - 1]] = zone
        if receiver is None:
            nxt[zones[-1]] = zones[0]
        else:
            nxt[zones[-1]] = receiver
            cost[zones[-1]] += 85 + draw.below(100)
        return zones

    first = 0
    while first < n:
        end = first + 72 + draw.below(449)
        if n - end < 24:
            end = n
        size = end - first
        length = min(size, max(3, size * (37 + draw.below(31)) // 100))
        ring = belt(first, length, None)
        reader = ring[draw.below(length)]
        readers.append(reader)
        cost[reader] += 36 + draw.below(90)
        first += length
        if first == end:
            inlets.append(ring[0])
            continue

        # One main feed enters this return loop. Reserve its upstream
        # end for loading and use separate junctions for the side belts.
        main = belt(first, (end - first) // 2 + 1, ring[draw.below(length)])
        inlets.append(main[0])
        first += len(main)
        junctions = list(main[1:])
        while first < end:
            length = 4 + draw.below(20)
            if end - first - length < 4:
                length = end - first
            j = draw.below(len(junctions))
            receiver = junctions[j]
            junctions[j] = junctions[-1]
            junctions.pop()
            spur = belt(first, length, receiver)
            inlets.append(spur[0])
            first += length

    return tuple(nxt), tuple(cost), inlets, readers


def generate(seed, n, m, horizon):
    """Select injection tests, reader restarts and individual zone checks."""
    nxt, cost, inlets, readers = _equipment(seed, n)
    starts = _Stream(3 * seed + 1)
    lengths = _Stream(3 * seed + 2)
    low = horizon // 2
    queries = []
    for i in range(m):
        kind = starts.below(10)
        if kind < 6:
            zone = inlets[starts.below(len(inlets))]
        elif kind < 8:
            zone = readers[starts.below(len(readers))]
        else:
            zone = starts.below(n)
        steps = horizon if i == 0 else low + lengths.below(horizon - low + 1)
        queries.append((zone, steps))
    return nxt, cost, tuple(queries)


def direct(nxt, cost, queries):
    """Return the arrival zone and signed drift in milliseconds."""
    results = []
    for zone, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[zone]
            zone = nxt[zone]
        results.append((zone, drift))
    return tuple(results)
