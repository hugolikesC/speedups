"""Ordered walks mixing repeated mergers with private circuits."""


def _answer(nxt, cost, start, steps):
    first = {}
    path = []
    prefix = [0]
    state = start
    while len(path) < steps and state not in first:
        first[state] = len(path)
        path.append(state)
        prefix.append(prefix[-1] + cost[state])
        state = nxt[state]
    if len(path) == steps:
        return state, prefix[-1]
    entry = first[state]
    turns, tail = divmod(steps - entry, len(path) - entry)
    return path[entry + tail], prefix[entry + tail] + turns * (prefix[-1] - prefix[entry])


def _alternate(label, links, charges, requests, short=False):
    # Every second request visits a component no other request can enter.
    nxt, cost = list(links), list(charges)
    queries = []
    stops = (1, 2, 0) if short else (10**15, 0, 2, 10**15 - 1, 17, 1, 31, 10**15 - 3)
    for i, pair in enumerate(requests):
        base = len(nxt)
        length = 1 if i % 2 == 0 else 2 + i % 3
        for j in range(length):
            nxt.append(base + (j + 1) % length)
            cost.append((1000000 - i - 3*j) * (1 if i % 4 < 2 else -1))
        queries.extend((pair, (base, stops[i % len(stops)])))
    expected = tuple(_answer(nxt, cost, s, k) for s, k in queries)
    return label, tuple(nxt), tuple(cost), tuple(queries), expected


def _short():
    return _alternate(
        "short dispatch", (4, 4, 5, 5, 6, 6, 6), (-8, 9, 4, 0, 7, -2, 11),
        ((0, 2), (1, 1), (4, 0), (2, 2), (3, 1), (5, 2), (0, 2)), short=True)


def _seam():
    # From 0 the first cycle state is 7 after three steps. One lap costs -3.
    requests = [(0, k) for k in range(2, 11)]
    requests.extend((s, 10**15 - s) for s in (0, 1, 2, 3, 6, 9))
    requests.extend(((1, 3), (2, 3), (0, 3)))
    return _alternate(
        "three-step entry", (4, 4, 5, 5, 6, 6, 7, 8, 9, 7),
        (11, -16, 28, 5, 20, -10, 7, 30, -12, -21), requests)


def _tree():
    # Twelve levels of binary fan-in. Potential differences telescope.
    links = [0] + [(i - 1) // 2 for i in range(1, 4095)]
    charges = [-900000 + 3 * (i - dest) for i, dest in enumerate(links)]
    requests = [(s, k) for k in (10, 11, 12, 10**15)
                for s in (4094, 4093, 2047, 2048, 3510, 2190)]
    return _alternate("binary intake", links, charges, requests)


def _comb():
    # State 7+i lies i+1 transitions above the ring. Its side entry adds one.
    count = 2603
    first_side = 7 + count
    links = [1, 2, 3, 4, 5, 6, 0]
    charges = [10, -7, 6, -13, 1, 8, -9]
    for i in range(count):
        links.append(6 + i if i else 0)
        charges.append(1000000 if i % 2 else -999999)
    links.extend(range(7, first_side))
    charges.extend(-i - 1 for i in range(count))
    distances = (0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, count-1)
    requests = [(first_side + i, 10**15 - i) for i in distances]
    requests.extend((first_side + count - 1, k)
                    for k in (0, 1, 2, 12, 552, 2400, 2603, 2604, 2605, 2610, 2611, 2612, 10**15))
    return _alternate("long side entries", links, charges, requests)


def _islands():
    links, charges, roots = [], [], []
    for period in (2, 3, 5, 7, 11, 13, 17):
        base = len(links)
        roots.append(base)
        links.extend(base + v for v in (4, 4, 5, 5, 6, 6))
        charges.extend((3, -4, 5, -6, 7, -8))
        for j in range(period):
            links.append(base + 6 + (j + 1) % period)
            charges.append((j + 1) * (period - 7))
    requests = [(base, 10**15) for base in roots]
    requests.extend((base + 3, 10**15 - 1) for base in reversed(roots))
    requests.extend((base + 1, 2) for base in roots)
    requests.extend((base, 10**15) for base in roots)
    return _alternate("interleaved periods", links, charges, requests)


def _zero_lap():
    # The half-lap excursions are large, yet the complete cycle costs zero.
    links = list(range(1, 1024)) + [0]
    charges = [1000000] * 512 + [-1000000] * 512
    requests = []
    for entry in (0, 511, 512, 1023):
        base = len(links)
        links.extend((base+4, base+4, base+5, base+5, base+6, base+6, entry))
        charges.extend((2, -2, 8, -8, -11, 11, 0))
        requests.extend((base + j, k) for j, k in
                        ((0, 3), (1, 4), (2, 515), (3, 1027), (1, 10**15), (0, 10**15-1)))
    return _alternate("zero lap phases", links, charges, requests)


def _scattered():
    # Number adjacent stages far apart to remove any ordering assumption.
    widths = (431, 137, 43, 11, 3, 1)
    n = sum(widths)
    labels = list(range(0, n, 2)) + list(reversed(range(1, n, 2)))
    links = list(range(n))
    charges = [0] * n
    start = 0
    for width, following in zip(widths, widths[1:]):
        for i in range(width):
            s = labels[start + i]
            links[s] = labels[start + width + i * following // width]
            charges[s] = (width - 2*i) * 47
        start += width
    charges[labels[-1]] = 1
    requests = [(labels[i], k) for k in (0, 4, 5, 6, 10**15)
                for i in (0, 1, 430, 215, 214, 137)]
    return _alternate("uneven intake", links, charges, requests)


def _sparse():
    # A long disconnected circuit is never queried.
    links = [4, 4, 5, 5, 6, 6, 7, 6] + list(range(9, 5900)) + [8]
    charges = [1, -2, 3, -4, 5, -6, 7, -8] + [123] * (5900 - 8)
    requests = ((0, 10**15), (1, 3), (0, 10**15), (3, 7), (5, 4))
    return _alternate("few active starts", links, charges, requests)


def cases():
    return (_short(), _seam(), _tree(), _comb(), _islands(), _zero_lap(),
            _scattered(), _sparse())
