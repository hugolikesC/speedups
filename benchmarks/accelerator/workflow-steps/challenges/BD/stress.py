"""Deterministic walks with repeated starts, reordered joins and signed totals."""


def _case(label, nxt, cost, queries):
    # Keep an orbit only for each requested start. Prefix i excludes the
    # cost at position i, which is still unpaid on arriving there.
    orbits = {}
    expected = []
    for start, steps in queries:
        if start not in orbits:
            first = {}
            path = []
            prefix = [0]
            x = start
            while x not in first:
                first[x] = len(path)
                path.append(x)
                prefix.append(prefix[-1] + cost[x])
                x = nxt[x]
            orbits[start] = path, prefix, first[x]
        path, prefix, entry = orbits[start]
        if steps < entry:
            expected.append((path[steps], prefix[steps]))
        else:
            turns, phase = divmod(steps - entry, len(path) - entry)
            index = entry + phase
            total = prefix[index] + turns * (prefix[-1] - prefix[entry])
            expected.append((path[index], total))
    return label, nxt, cost, queries, tuple(expected)


def cases():
    limit = 10**15
    tiny = _case(
        "cheap repeats", (1, 3, 3, 1, 2), (-5, 7, 9, -7, 1),
        ((0, 0), (1, 1), (0, 1), (3, 0), (0, 2), (1, 1), (4, 3), (4, 1), (0, 0)))
    fixed = _case(
        "one signed loop", (0,), (-1000000,),
        tuple((0, k) for k in (limit, 1, 0, 2**49, 2**49 - 1, 1, limit - 1, limit)))

    tail = 4097
    period = 19
    links = tuple(range(1, tail + period)) + (tail,)
    costs = [3 * (i % 23) - 31 for i in range(len(links))]
    costs[tail - 1], costs[tail], costs[-1] = 1000000, -977777, 333337
    boundary = tuple((0, tail + step) for step in
                     (period + 1, period, period - 1, 1, 0, -1, 0, period))
    boundary += ((tail, 0), (tail - 1, 1), (tail, period), (0, limit),
                 (0, 0), (tail, limit), (0, tail), (0, limit))
    edge = _case("marked ring entry", links, tuple(costs), boundary)

    # Each twig feeds a different part of the main route. Some share
    # an attachment. Reverse the exact same batch to change discovery order.
    links = list(range(1, 28)) + [23]
    requests = [(0, limit), (0, 0), (7, 20)]
    for attach in (3, 19, 25, 3, 8, 17):
        a = len(links)
        links.extend((attach, a, a + 1, a + 2))
        requests.extend(((a, limit), (a + 1, 6), (a + 2, 7), (a + 3, 8),
                         (a + 3, 5), (a + 2, 7), (a + 3, limit - 1)))
    links = tuple(links)
    costs = tuple(i * (i - 37) + 11 for i in range(len(links)))
    requests = tuple(requests)
    forward = _case("spine first", links, costs, requests)
    backward = _case("twigs first", links, costs, requests[::-1])

    zero = _case(
        "zero net rotation", (2, 4, 5, 1, 0, 3), (1000000, -6, -999994, 159, -160, 1),
        tuple((x, k) for x in (5, 0, 2, 5, 4, 1)
              for k in (limit, 12, 6, 5, 1, 0, limit - 1)))
    opposite = _case(
        "opposite ledgers", (1, 2, 0, 4, 5, 3, 6, 0, 0, 3, 3, 7, 9, 8, 10),
        (999999, 1, 999998, -999999, -1, -999998, 500000, 20, -20, -21, 21,
         35, -36, -35, 36),
        tuple((x, k) for k in (0, 1, 2, limit, limit - 1, limit)
              for x in (11, 12, 13, 14, 6, 1, 4, 11)))

    # In this binary tree the distance to the root is the level of x.
    links = (0,) + tuple((i - 1) // 2 for i in range(1, 2048))
    costs = tuple(i - 801 if i % 2 else 400 - i for i in range(len(links)))
    queries = []
    for x in (2047, 2046, 1022, 511, 1, 0, 2047, 1023):
        level = (x + 1).bit_length() - 1
        queries.extend((x, k) for k in
                       (limit, level + 1, level, max(0, level - 1), 0, level, 1, limit))
    tree = _case("shared ancestors", links, costs, tuple(queries))
    return tiny, fixed, edge, forward, backward, zero, opposite, tree
