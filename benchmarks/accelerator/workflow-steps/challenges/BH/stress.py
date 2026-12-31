"""Analytic walk cases where matching costs do not identify the component."""


def _short():
    # Only nine transitions are requested across 2,048 disconnected pairs.
    nxt = tuple(i ^ 1 for i in range(4096))
    cost = (6, -4) * 2048
    queries = ((4079, 0), (0, 1), (4094, 1), (1, 2), (3, 3), (4095, 1), (0, 1))
    expected = ((4079, 0), (1, 6), (4095, 6), (1, 2), (2, -2), (4094, -4), (1, 6))
    return "sparse pair probes", nxt, cost, queries, expected


def _constant(h):
    # Different periods have identical costs at every common horizon.
    rings = (tuple(range(0, 63, 2)), tuple(range(1, 63, 2)), tuple(range(95, 62, -1)))
    nxt = [0] * 96
    queries, expected = [], []
    for ring in rings:
        for i, x in enumerate(ring):
            nxt[x] = ring[(i + 1) % len(ring)]
    for k in (0, 1, 30, 31, 32, 33, 34, h - 1, h, h):
        for ring in rings:
            queries.append((ring[-1], k))
            expected.append((ring[(k - 1) % len(ring)], -1000000 * k))
    return "equal rate unequal periods", tuple(nxt), (-1000000,) * 96, tuple(queries), tuple(expected)


def _reverse(h):
    # The same five state costs sum to zero, in either traversal direction.
    nxt = (1, 2, 3, 4, 0, 9, 5, 6, 7, 8)
    cost = (1000000, -999999, 37, -21, -17) * 2
    potential = (0, 1000000, 1, 38, 17, 0)
    queries, expected = [], []
    for k in (0, 1, 2, 4, 5, 6, h - 1, h):
        for x in (0, 2, 4):
            forward = (x + k) % 5
            backward = (x - k) % 5
            queries.extend(((x, k), (x + 5, k)))
            expected.append((forward, potential[forward] - potential[x]))
            expected.append((backward + 5, potential[x + 1] - potential[backward + 1]))
    return "opposite zero sum tours", nxt, cost, tuple(queries), tuple(expected)


def _tolls(h):
    # Each ring charges once per turn, at a different position.
    nxt, cost, queries, expected = [], [], [], []
    for period, toll in ((1, 0), (2, 1), (3, 0), (6, 4)):
        base = len(nxt)
        for i in range(period):
            nxt.append(base + (i + 1) % period)
            cost.append(1000000 if i == toll else 0)
        for i in (0, period - 1):
            distance = (toll - i) % period
            for k in (distance, distance + 1, period, period + 1, h - 1, h):
                hits = (k + period - 1 - distance) // period
                queries.append((base + i, k))
                expected.append((base + (i + k) % period, 1000000 * hits))
    return "equal toll per turn", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _tails(h):
    # Even and odd IDs form separate tails and seven-state rings.
    length = 2503
    nxt, cost, queries, expected = [], [], [], []
    for i in range(length):
        for side in (0, 1):
            j = i + 1 if i + 1 < length else length + 4 * side
            nxt.append(2 * j + side)
            cost.append(2 * i + 1 - length)
    for phase in range(7):
        for side in (0, 1):
            nxt.append(2 * (length + (phase + 1) % 7) + side)
            cost.append(19 + 2 * phase + 1 - 7)

    for start in (0, 1198, length - 1):
        d = length - start
        for k in (0, d - 1, d, d + 1, d + 6, d + 7, d + 8, h - 1, h):
            t = min(d, k)
            amount = t * (2 * start + t - length)
            for side in (0, 1):
                queries.append((2 * start + side, k))
                if k < d:
                    expected.append((2 * (start + k) + side, amount))
                else:
                    a = side * 4
                    b = (a + k - d) % 7
                    # Ring cost is 19 plus a difference of j*(j-7).
                    total = amount + 19 * (k - d) + b * (b - 7) - a * (a - 7)
                    expected.append((2 * (length + b) + side, total))
    return "different tail entry phases", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _trees(h):
    # Two complete binary trees have the same costs at each depth.
    nxt, cost, queries, expected = [], [], [], []
    for node in range(1, 512):
        for side in (0, 1):
            nxt.append(2 * (max(1, node // 2) - 1) + side)
            cost.append(node.bit_length() - 1 - 7)
    for node in (510, 511, 256, 257):
        depth = node.bit_length() - 1
        for k in (0, 1, 2, depth - 1, depth, depth + 1, h):
            t = min(k, depth)
            level_sum = t * (2 * depth - t + 1) // 2
            for side in (1, 0):
                queries.append((2 * (node - 1) + side, k))
                expected.append((2 * ((node >> t) - 1) + side, level_sum - 7 * k))
    return "matched branching trees", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _silent(h):
    # No result can be distinguished by the counter alone.
    nxt, queries, expected = [], [], []
    for stride in (1, -1, 17):
        base = len(nxt)
        nxt.extend(base + (i + stride) % 257 for i in range(257))
        for start in (13, 256):
            for k in (0, 1, 16, 256, 257, 258, h - 1, h):
                queries.append((base + start, k))
                expected.append((base + (start + stride * k) % 257, 0))
    return "silent different strides", tuple(nxt), (0,) * len(nxt), tuple(queries), tuple(expected)


def _limits(h):
    # Equal self-loop charges leave a one-unit difference from the first step.
    turns = 922337203685477
    nxt, cost, queries, expected = [], [], [], []
    for sign, residual in ((1, 5807), (1, 5808), (-1, 5808), (-1, 5809)):
        base = len(nxt)
        nxt.extend((base + 1, base + 1))
        cost.extend((sign * residual, sign * 10000))
        for k in (0, 1, turns, turns + 1, turns + 2, h):
            queries.append((base, k))
            if k:
                expected.append((base + 1, sign * (residual + 10000 * (k - 1))))
            else:
                expected.append((base, 0))
    return "unit gaps at signed limits", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def cases():
    h = 10**15
    return (_short(), _constant(h), _reverse(h), _tolls(h), _tails(h),
            _trees(h), _silent(h), _limits(h))
