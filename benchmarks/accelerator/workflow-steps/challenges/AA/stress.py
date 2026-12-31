"""Eight signed walk families with closed-form answers."""


def _cheap():
    # A direct lookup is enough. The last edge wraps to a positive state.
    nxt = tuple(range(1, 257)) + (0,)
    cost = (17, -17) * 128 + (17,)
    queries = ((256, 1), (0, 0), (1, 1), (255, 0), (0, 1), (256, 1))
    expected = ((0, 17), (0, 0), (2, -17), (255, 0), (1, 17), (0, 17))
    return "one-step", nxt, cost, queries, expected


def _balanced(h, m):
    nxt, cost = (1, 0), (m, -m)
    queries = tuple((s, k) for k in (h, h - 1, 0, 1, 2, 3, 99, h) for s in (1, 0))
    expected = tuple(((s + k) % 2, cost[s] if k % 2 else 0) for s, k in queries)
    return "balanced-pair", nxt, cost, queries, expected


def _one_unit(h, m):
    # Two disconnected pairs differ in the sign of their one-unit drift.
    nxt = (1, 0, 3, 2)
    cost = (m, 1 - m, -m, m - 1)
    queries = tuple((s, k) for k in (0, h, 1, 2, 3, 255, 256, h - 1, 2**49)
                    for s in (3, 0, 2, 1))
    expected = []
    for s, k in queries:
        pairs, odd = divmod(k, 2)
        drift = pairs if s < 2 else -pairs
        expected.append((nxt[s] if odd else s, drift + odd * cost[s]))
    return "unit-drift", nxt, cost, queries, tuple(expected)


def _odd_ring(h, m):
    # An odd number of alternating terms leaves one positive term per lap.
    order = (4, 0, 8, 1, 6, 3, 5, 2, 7)
    nxt = [0] * 9
    cost = [0] * 9
    for i, s in enumerate(order):
        nxt[s] = order[(i + 1) % 9]
        cost[s] = -m if i % 2 else m

    def prefix(pos):
        laps, r = divmod(pos, 9)
        return m * (laps + r % 2)

    requests = tuple((i, k) for i in (8, 0, 7, 4, 1)
                     for k in (1, 0, 2, 8, 9, 10, 18, 19, h - 1, h))
    queries = tuple((order[i], k) for i, k in requests)
    expected = tuple((order[(i + k) % 9], prefix(i + k) - prefix(i))
                     for i, k in requests)
    return "odd-seam", tuple(nxt), tuple(cost), queries, expected


def _signed_limit(h, m):
    # Every two steps charge -2**19. After 2**45 steps the total is -2**63.
    nxt = (1, 2, 3, 4, 5, 0)
    cost = (m - 2**19, -m) * 3
    edge = 2**45
    queries = tuple((s, k) for s in (0, 1, 4, 5)
                    for k in (edge - 1, edge, edge + 1, edge + 2, 0, 1, 6, h))
    expected = tuple(((s + k) % 6, -(k // 2) * 2**19 + (k % 2) * cost[s])
                     for s, k in queries)
    return "signed-limit", nxt, cost, queries, expected


def _long_tail(h):
    length = 4097
    nxt = tuple(range(1, length + 4)) + (length,)
    cost = (23, -23) * 2048 + (23, -47, 53, -59, 53)

    def prefix(pos):
        if pos < length:
            return 23 * (pos % 2)
        # The tail contributes 23 and the four-step ring contributes zero.
        return 23 + (0, -47, 6, -53)[(pos - length) % 4]

    queries = []
    expected = []
    for start in (0, 1, length - 3, length - 1, length, length + 2):
        remaining = max(length - start, 0)
        for k in (max(0, remaining - 1), remaining, remaining + 1, remaining + 3,
                  remaining + 4, remaining + 5, h - 1, h, 0, remaining):
            pos = start + k
            end = pos if pos < length else length + (pos - length) % 4
            queries.append((start, k))
            expected.append((end, prefix(pos) - prefix(start)))
    return "tail-seam", nxt, cost, tuple(queries), tuple(expected)


def _merge(h, m):
    # Adjacent levels have opposite potentials. Edge costs telescope up
    # to the root. Each subsequent step incurs a positive self-loop cost.
    def potential(x):
        depth = (x + 1).bit_length() - 1
        return x * (-1000 if depth % 2 else 1000)

    nxt = (0,) + tuple((x - 1) // 2 for x in range(1, 511))
    cost = (m,) + tuple(potential(x) - potential(nxt[x]) for x in range(1, 511))
    queries = tuple((s, k) for k in (h, 7, 8, 9, 1, 0, h - 1)
                    for s in (510, 509, 253, 254, 1, 2, 0, 510))
    expected = []
    for s, k in queries:
        up = min(k, (s + 1).bit_length() - 1)
        end = ((s + 1) >> up) - 1
        expected.append((end, potential(s) - potential(end) + m * (k - up)))
    return "merging-signs", nxt, cost, queries, tuple(expected)


def _free_steps(h, m):
    # Zero charges can hide incorrect endpoints even on one-step walks.
    nxt = (1, 2, 3, 4, 5, 6, 7, 0)
    cost = (m, 0, -m, 0, 5, 0, -5, 0)
    prefix = (0, m, m, 0, 0, 5, 5, 0)
    queries = tuple((s, k) for k in (1, 2, 7, 8, 9, h - 1, h) for s in range(8))
    expected = tuple(((s + k) % 8, prefix[(s + k) % 8] - prefix[s]) for s, k in queries)
    return "free-steps", nxt, cost, queries, expected


def cases():
    h, m = 10**15, 1000000
    return (_cheap(), _balanced(h, m), _one_unit(h, m), _odd_ring(h, m),
            _signed_limit(h, m), _long_tail(h), _merge(h, m), _free_steps(h, m))
