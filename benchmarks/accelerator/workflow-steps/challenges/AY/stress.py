"""Walks whose requested components occupy only part of the state space."""


def _case(label, size, live, pattern, requests, results):
    # Every edge outside the selected components stays outside them.
    unused = [v for v in range(size) if v not in live]
    nxt = [0] * size
    cost = [0] * size
    for i, v in enumerate(unused):
        if pattern == "tail":
            nxt[v] = unused[max(0, i - 1)]
            cost[v] = 1000000 - i
        elif pattern == "ring":
            nxt[v] = unused[(i + 1) % len(unused)]
            cost[v] = i - 1000000
        elif pattern == "tree":
            nxt[v] = unused[i // 2]
            cost[v] = 13 * i - 42
        else:
            nxt[v] = v
            cost[v] = 1000000
    for v, (target, charge) in live.items():
        nxt[v] = target
        cost[v] = charge
    return label, tuple(nxt), tuple(cost), tuple(requests), tuple(results)


def _matched(pattern):
    # The tail pays -1. The cycle pays 7, with prefixes 0, -7 and 12.
    a, b, c, d, e = 5119, 37, 0, 411, 95
    live = {a: (b, 999999), b: (c, -1000000), c: (d, -7), d: (e, 19), e: (c, -5)}
    h = 10**15
    q = (h - 1) // 3
    requests = (
        (a, 0), (a, 1), (a, 2), (a, 3), (a, 4), (a, 5), (a, 6),
        (a, h), (b, 1), (b, h - 1), (d, 2), (e, h), (c, h - 1), (a, 2),
    )
    results = (
        (a, 0), (b, 999999), (c, -1), (d, -8), (e, 11), (c, 6), (d, -1),
        (e, 7 * q + 4), (c, -1000000), (e, 7 * q - 999995),
        (c, 14), (c, 7 * q - 5), (c, 7 * q), (c, -1),
    )
    return _case("dormant-" + pattern, 5200, live, pattern, requests, results)


def _alternating():
    # Odd state numbers form a tail. The first k odd costs sum to k*k.
    # The last two states exchange opposite charges on alternate steps.
    length = 2151
    entry = 2 * length + 1
    live = {2 * i + 1: (2 * i + 3, 2 * i + 1) for i in range(length)}
    live[entry] = (entry + 2, 1000000)
    live[entry + 2] = (entry, -1000000)
    requests = []
    results = []
    for i in (0, length - 2, 1, length):
        remaining = length - i
        for k in (0, max(0, remaining - 1), remaining, remaining + 1,
                  remaining + 2, remaining + 3, 10**15 - 1, 10**15):
            j = min(length, i + k)
            phase = (i + k - j) % 2
            requests.append((2 * i + 1, k))
            results.append((2 * (j + phase) + 1, j * j - i * i + phase * 1000000))
    return _case("odd-tail", 5000, live, "fixed", requests, results)


def _rotations():
    # Along each ring, the state differences telescope to start minus
    # finish. The two constant charges have opposite signs.
    a = (249, 7, 90, 11)
    b = (31, 250, 8, 71, 3, 108, 6)
    live = {}
    for ring, rate in ((a, 700000), (b, -700000)):
        for x, y in zip(ring, ring[1:] + ring[:1]):
            live[x] = (y, rate + x - y)
    requests = []
    results = []
    h = 10**15
    for i, k in enumerate((0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 15, 28,
                           10**12 + 1, h - 7, h - 1, h)):
        for ring, rate, j in ((a, 700000, i), (b, -700000, i),
                              (a, 700000, i + 2), (b, -700000, i + 3)):
            x = ring[j % len(ring)]
            y = ring[(j + k) % len(ring)]
            requests.append((x, k))
            results.append((y, k * rate + x - y))
    return _case("opposing-rings", 251, live, "tree", requests, results)


def _merging():
    # Within this component, the local number halves on every step.
    # Its squared decrease telescopes, even after reaching zero.
    ids = tuple(3 * i + 2 for i in range(63))
    live = {}
    for i, x in enumerate(ids):
        parent = i // 2
        live[x] = (ids[parent], i * i - parent * parent - 31)
    work = [(i, 10**15) for i in range(31, 63)]
    work.extend((i, k) for k in (0, 1, 4, 5, 6, 7, 8, 10**15) for i in (62, 61, 37, 0))
    requests = []
    results = []
    for i, k in work:
        j = i >> min(k, i.bit_length())
        requests.append((ids[i], k))
        results.append((ids[j], i * i - j * j - 31 * k))
    return _case("merging-island", 197, live, "ring", requests, results)


def cases():
    empty = _case("no-requests", 31, {}, "ring", (), ())
    # A literal loop needs five transitions across the whole batch.
    tiny = _case(
        "five-transitions", 6000,
        {5999: (125, 13), 125: (4901, -17), 4901: (5999, 4)},
        "tail",
        ((5999, 0), (125, 1), (4901, 2), (5999, 1), (125, 1)),
        ((5999, 0), (4901, -17), (125, 17), (125, 13), (4901, -17)),
    )
    steps = (10**15, 1, 0, 10**15 - 1, 14, 10**15)
    meter = _case(
        "isolated-meter", 257, {137: (137, -1000000)}, "tree",
        [(137, k) for k in steps], [(137, -1000000 * k) for k in steps],
    )
    return (empty, tiny, _matched("tail"), _matched("ring"),
            meter, _alternating(), _rotations(), _merging())
