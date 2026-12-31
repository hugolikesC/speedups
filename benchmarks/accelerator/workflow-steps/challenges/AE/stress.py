"""Exact weighted walk cases with uneven numbers of incoming edges."""

HUGE = 10**15


def _walk(nxt, cost, x, steps):
    # Save the cost and the remaining distance at each first arrival.
    seen = {}
    value = 0
    while steps and x not in seen:
        seen[x] = steps, value
        value += cost[x]
        x = nxt[x]
        steps -= 1
    if steps:
        old_steps, old_value = seen[x]
        laps, remainder = divmod(steps, old_steps - steps)
        value += laps * (value - old_value)
        for _ in range(remainder):
            value += cost[x]
            x = nxt[x]
    return x, value


def _case(label, links, initial, requests):
    nxt = tuple(links)
    cost = tuple(initial) + tuple((37 * i + 1) * (-1 if i % 2 else 1)
                                  for i in range(len(initial), len(nxt)))
    queries = tuple(requests)
    expected = tuple(_walk(nxt, cost, x, k) for x, k in queries)
    return label, nxt, cost, queries, expected


def _chain(links, parent, length):
    for _ in range(length):
        links.append(parent)
        parent = len(links) - 1
    return parent


def cases():
    # Six departure charges suffice despite a hub with 4095 incoming edges.
    yield _case("short spokes", [1, 0] + [0] * 4094, (7, -9),
                ((4095, 1), (4094, 0), (4095, 2), (1, 1), (0, 1), (4095, 1)))

    # The last tail state points to the last vertex of an existing cycle.
    links = [1, 2, 3, 4, 0]
    tip = _chain(links, 4, 3000)
    links.extend([tip] * 329)
    queries = [(0, HUGE), (tip, 2999), (tip, 3000), (tip, 3001)]
    for leaf in (tip + 1, tip + 329):
        queries.extend((leaf, k) for k in (0, 1, 3000, 3001, 3002, 3005, 3006, 3007, HUGE))
    yield _case("last tail edge", links, (17, -4, 0, 12, -22), queries)

    # All eleven cycle phases receive feeders in sharply different numbers.
    links = list(range(1, 11)) + [0]
    queries = [(0, HUGE)]
    for port, count in enumerate((1536, 512, 257, 127, 63, 31, 15, 8, 4, 2, 1)):
        links.extend([port] * count)
        queries.extend((len(links) - 1, k) for k in (1, 11, 12, HUGE))
    yield _case("unequal ports", links, (-1000000,) + tuple(range(1, 11)), queries)

    # Two disconnected fixed points accumulate opposite signed extremes.
    links = [0, 1] + [int(i % 53 == 0) for i in range(2, 643)]
    queries = [(x, k) for k in (HUGE, 0, 1, HUGE - 1) for x in (0, 1, 53, 54, 636, 642)]
    yield _case("paired sinks", links, (-1000000, 1000000), queries)

    # Reveal the spine in short pieces, then stop walks between merges.
    links = [1, 0]
    _chain(links, 1, 180)
    queries = [(0, HUGE)] + [(x, HUGE) for x in range(11, 182, 10)]
    for hub, count in ((11, 1), (62, 113), (103, 7), (164, 367), (181, 2)):
        links.extend([hub] * count)
        leaf = len(links) - 1
        queries.extend((leaf, k) for k in (7, 31, hub - 1, hub, hub + 1, HUGE - 1, HUGE))
    queries.extend(((leaf, 64), (leaf, 31), (leaf, 64)))
    yield _case("zero lap spine", links, (1000000, -1000000), queries)

    # Branches have equal depth but different costs and numbers of leaves.
    links = [1, 2, 0]
    common = _chain(links, 1, 18)
    queries = [(0, HUGE), (common, HUGE)]
    for count in (25, 64, 250, 1):
        lower = _chain(links, common, 8)
        upper = _chain(links, lower, 9)
        queries.extend(((lower, HUGE), (upper, HUGE)))
        links.extend([upper] * count)
        queries.extend((len(links) - 1, k) for k in (1, 9, 10, 11, 17, 18, 19, 35, 36, HUGE))
    yield _case("sibling branches", links, (6, -9, 13), queries)

    # Permute a tree so numeric adjacency no longer reflects route order.
    labels = [(89 * i + 226) % 257 for i in range(257)]
    links = [None] * len(labels)
    for i, label in enumerate(labels):
        if i < 3:
            parent = (i + 1) % 3
        else:
            parent = 2 if i % 13 == 0 else (i - 2) // 4
        links[label] = labels[parent]
    queries = [(labels[i], k) for i in (256, 13, 108, 1, 72, 132, 12, 256)
               for k in (HUGE, 1, 2, 3, 4, 5, 0, HUGE - 1)]
    yield _case("shuffled tree", links, (), queries)

    # A potential difference telescopes across any number of laps.
    size, period, port = 6000, 4093, 4090
    nxt = tuple(range(1, period)) + (0,) + (port,) * (size - period)
    potential = tuple(i * (i + 3) % 50021 for i in range(size))
    cost = tuple(250000 + potential[y] - potential[x] for x, y in enumerate(nxt))
    queries = tuple((x, k) for x in (5999, 0, 4093, 4092, 5999)
                    for k in (0, 1, 3, 4, period, period + 1, HUGE - 1, HUGE))
    expected = []
    for x, k in queries:
        if k == 0:
            y = x
        elif x < period:
            y = (x + k) % period
        else:
            y = (port + k - 1) % period
        expected.append((y, 250000 * k + potential[y] - potential[x]))
    yield "long rim", nxt, cost, queries, tuple(expected)
