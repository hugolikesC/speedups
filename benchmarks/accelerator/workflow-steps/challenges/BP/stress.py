"""Walks whose equal costs, totals or requests hide a late change."""


def _short():
    # A direct loop needs just 67 steps. The last state takes a different
    # first edge before reaching the same absorbing state.
    nxt = (0,) * 4096 + (1,)
    cost = (31,) * 4096 + (-11,)
    queries = ((17, 1),) * 57 + (
        (4096, 1), (4096, 0), (4096, 2), (4096, 3), (1, 3), (17, 1), (0, 0),
    )
    expected = ((0, 31),) * 57 + (
        (1, -11), (4096, 0), (0, 20), (0, 51), (0, 93), (0, 31), (0, 0),
    )
    return "late short change", nxt, cost, queries, expected


def _free_tail(limit):
    length = 4096
    nxt = tuple(range(1, length + 3)) + (length,)
    cost = (0,) * length + (1000000, -1000000, 23)
    queries = tuple((0, k) for k in range(length - 44, length + 5)) + (
        (0, 0), (length - 1, 1), (length - 1, 2), (length, 1),
        (length + 1, 1), (length + 2, 1), (0, limit), (1, limit),
        (length, limit), (length + 1, limit - 1), (length + 2, limit),
    )

    def at(t):
        if t < length:
            return t, 0
        laps, phase = divmod(t - length, 3)
        return length + phase, 23 * laps + (0, 1000000, 0)[phase]

    expected = []
    for start, k in queries:
        end, value = at(start + k)
        expected.append((end, value - at(start)[1]))
    return "free tail toll", nxt, cost, queries, tuple(expected)


def _last_edge(limit):
    size = 4096
    nxt = tuple(range(1, size)) + (0,)
    cost = (-1000000,) * (size - 1) + (1000000,)
    queries = tuple((s, size // 2) for s in range(40)) + (
        (2047, 2048), (2048, 2048), (4095, 0), (4095, 1), (4095, 4096),
        (0, 4095), (0, 4096), (0, 4097), (0, limit), (1, limit - 1),
        (4095, limit), (4095, limit - 1),
    )
    expected = []
    for start, k in queries:
        crossings, end = divmod(start + k, size)
        # Each wrap replaces a negative million by a positive million.
        expected.append((end, 2000000 * crossings - 1000000 * k))
    return "last edge rebate", nxt, cost, queries, tuple(expected)


def _parallel(limit):
    # Even and odd labels form separate chains with opposite terminal fees.
    depth = 2999
    terminal = 2 * depth
    nxt = tuple(range(2, terminal + 2)) + (terminal, terminal + 1)
    cost = (7,) * terminal + (1000000, -1000000)
    queries = tuple((lane, k) for k in range(depth - 14, depth + 1)
                    for lane in (0, 1))
    queries += tuple((lane, k) for k in (0, depth + 1, depth + 2, limit)
                     for lane in (0, 1))
    queries += ((5996, 1), (5997, 2), (5998, limit), (5999, limit), (0, depth))
    expected = []
    for start, k in queries:
        position, lane = divmod(start, 2)
        regular = min(k, depth - position)
        fee = (1000000, -1000000)[lane]
        expected.append((start + 2 * regular, 7 * regular + fee * (k - regular)))
    return "twin approaches", nxt, cost, queries, tuple(expected)


def _fan(limit):
    # Only the last feeder skips the first state of the shared path.
    hub = 2048
    length = 1024
    entry = hub + length
    nxt = (hub,) * (hub - 1) + (hub + 1,) + tuple(range(hub + 1, entry + 2)) + (entry,)
    cost = (-3,) * entry + (41, -41)
    queries = tuple((41 * i, length + 1) for i in range(49)) + (
        (hub - 1, length + 1), (hub - 1, length), (hub - 1, 0), (hub - 1, 1),
        (hub, length), (hub, length + 1), (entry - 1, 3), (entry, 1),
        (0, limit), (hub - 1, limit), (hub, limit), (0, length + 1),
    )
    expected = []
    for start, k in queries:
        if k == 0:
            expected.append((start, 0))
            continue
        distance = entry - start if start >= hub else length + int(start != hub - 1)
        if k <= distance:
            expected.append((entry - distance + k, -3 * k))
        else:
            phase = (k - distance) & 1
            expected.append((entry + phase, -3 * distance + 41 * phase))
    return "shorter feeder", nxt, cost, queries, tuple(expected)


def _silent(limit):
    # All costs and prefix sums agree. Only the final state reveals progress.
    nxt = (0,) + tuple(range(4095))
    cost = (0,) * 4096
    queries = tuple((80 * i, limit) for i in range(1, 51)) + (
        (4095, 0), (4095, 1), (4095, 95), (4095, 96), (4095, 2003),
        (4095, 4094), (4095, 4095), (4095, 4096), (4095, limit), (0, limit),
    )
    expected = tuple((max(0, start - k), 0) for start, k in queries)
    return "silent descent", nxt, cost, queries, expected


def _adjacent_periods(limit):
    # Interleave three rings. Move the final label of the first ring to
    # the last ring to straddle a power of two without adjacent state IDs.
    n = 3072
    rings = (tuple(range(0, n - 3, 3)), tuple(range(1, n, 3)),
             tuple(range(2, n, 3)) + (n - 3,))
    nxt, cost, queries, expected = [-1] * n, [0] * n, [], []
    lengths = (0, 1, 1021, 1022, 1023, 1024, 1025, 2047, 2048, 2049,
               limit - 2, limit - 1, limit)
    for ring, toll in zip(rings, (71, -79, 83)):
        size = len(ring)
        for state, following in zip(ring, ring[1:] + ring[:1]):
            nxt[state] = following
        cost[ring[-2]], cost[ring[-1]] = toll, -toll
        requests = [(0, k) for k in lengths]
        requests.extend(((size - 1, 0), (size - 1, 1), (size - 1, limit),
                         (size - 2, limit)))
        for start, k in requests:
            queries.append((ring[start], k))
            end = (start + k) % size
            # The potential equals the toll at the last state only.
            change = int(end == size - 1) - int(start == size - 1)
            expected.append((ring[end], toll * change))
    return "neighboring periods", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _near_balance(limit):
    half = 2500
    size = 2 * half
    nxt = tuple(range(1, size)) + (0,)
    cost = (1000000,) * half + (-1000000,) * (half - 1) + (-999999,)
    queries = ((half, limit),) * 52 + (
        (half, limit - 1), (half, 0), (half, 1), (0, limit), (0, limit - 1),
        (0, half), (0, size - 1), (0, size), (size - 1, 1), (size - 1, 2),
        (half - 1, limit - 1), (half, limit),
    )
    expected = []
    for start, k in queries:
        laps, end = divmod(start + k, size)
        # Every complete lap gains one. Within a lap the running total
        # rises and falls by one million per edge until the final correction.
        slope = min(end, size - end) - min(start, size - start)
        expected.append((end, laps + 1000000 * slope))
    return "one per lap", nxt, cost, queries, tuple(expected)


def cases():
    limit = 10**15
    return (_short(), _free_tail(limit), _last_edge(limit), _parallel(limit),
            _fan(limit), _silent(limit), _adjacent_periods(limit), _near_balance(limit))
