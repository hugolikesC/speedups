"""Boundary cases for walks with signed costs and shifted cycle phases."""


def _case(label, nxt, cost, records):
    queries = tuple((s, t) for s, t, _, _ in records)
    answers = tuple((end, value) for _, _, end, value in records)
    return label, tuple(nxt), tuple(cost), queries, answers


def _short():
    # Only eleven steps in total. Each pair of opposite rewards nets one.
    nxt = tuple(x + 1 if x % 2 == 0 else x - 1 for x in range(4096))
    cost = (1000000, -999999) * 2048
    records = (
        (4095, 0, 4095, 0),
        (0, 1, 1, 1000000),
        (1, 1, 0, -999999),
        (17, 2, 17, 1),
        (4094, 3, 4095, 1000001),
        (1, 3, 0, -999998),
        (0, 1, 1, 1000000),
    )
    return _case("eleven steps", nxt, cost, records)


def _pulse(limit):
    # A bonus applies when leaving the last phase, never on arrival.
    ring = (4, 1, 6, 0, 5, 2, 3)
    nxt = [0] * 7
    for phase, state in enumerate(ring):
        nxt[state] = ring[(phase + 1) % 7]
    cost = [-100000] * 7
    cost[ring[-1]] += 900001
    records = []
    for p in (6, 1, 4, 0, 5, 3, 2):
        wrap = 7 - p
        exact = limit - (limit + p) % 7
        for steps in (wrap - 1, wrap, wrap + 1, 0, 7, exact, exact - 1, limit):
            turns, end = divmod(p + steps, 7)
            records.append((ring[p], steps, ring[end], 900001 * turns - 100000 * steps))
    return _case("bonus on departure", nxt, cost, records)


def _backward(limit):
    # Each move descends three labels. Differences of the quadratic
    # potential cancel except at the two endpoints.
    nxt = tuple((x - 3) % 13 for x in range(13))
    potential = tuple(1300 * (x - 6)**2 for x in range(13))
    cost = tuple(potential[x] - potential[nxt[x]] - 810000 for x in range(13))
    records = []
    for x in (0, 12, 2, 6, 3, 11, 8):
        for steps in (0, 1, 12, 13, 14, limit, limit - 13, limit - x):
            end = (x - 3 * steps) % 13
            total = potential[x] - potential[end] - 810000 * steps
            records.append((x, steps, end, total))
    return _case("backward stride", nxt, cost, records)


def _twins(limit):
    # Odd labels replay the even cycle two phases ahead, with an extra
    # 125000 per step. The underlying six rewards sum to zero.
    wave = (500000, -700000, 0, 13579, -13579, 200000)
    nxt = tuple((x + 2) % 12 for x in range(12))
    cost = []
    for p in range(6):
        cost.extend((wave[p], wave[(p + 2) % 6] + 125000))
    records = []
    for p in range(6):
        even = 2 * p
        odd = 2 * ((p - 2) % 6) + 1
        for steps in (1, 6, 7, 0, limit - p):
            residual = sum((wave + wave)[p:p + steps % 6])
            records.append((even, steps, (even + 2 * steps) % 12, residual))
            records.append((odd, steps, (odd + 2 * steps) % 12, residual + 125000 * steps))
    return _case("offset twins", nxt, cost, records)


def _ramp(limit):
    depth = 4097
    ring = (-1000000, 0, 1000000, 14, -15)
    nxt = tuple(range(1, depth + 5)) + (depth,)
    cost = tuple(1000000 - 3 * (depth - 1 - i) for i in range(depth)) + ring
    records = []
    for start in (depth - 1, 0, 1, 127, depth - 2, depth, depth + 1, depth + 4):
        distance = max(depth - start, 0)
        for steps in (max(0, distance - 1), distance, distance + 1, distance + 4,
                      distance + 5, distance + 6, limit - 1, limit):
            # Arithmetic progression through the final positive million.
            count = min(distance, steps)
            total = count * (2 * cost[start] + 3 * (count - 1)) // 2
            end = start + count
            if steps > count:
                offset = end - depth
                laps, rest = divmod(steps - count, 5)
                total += sum((ring + ring)[offset:offset + rest]) - laps
                end = depth + (offset + rest) % 5
            records.append((start, steps, end, total))
    return _case("opposite entry charges", nxt, cost, records)


def _merges(limit):
    # At each of four phases, pairs of branches merge by halving their
    # branch number. Branch zero is the cycle.
    wave = (400000, -400000, 120000, -120000)
    nxt, cost, records = [], [], []
    for branch in range(64):
        for phase in range(4):
            nxt.append(4 * (branch // 2) + (phase + 1) % 4)
            cost.append(5000 * branch + 12000 + wave[phase])

    # F(b) - F(b//2) = b counts all branch charges by telescoping.
    def weight(b):
        return 2 * b - b.bit_count()

    for b, p in ((63, 2), (62, 2), (31, 3), (35, 1), (34, 1), (17, 2), (0, 0), (1, 3)):
        distance = b.bit_length()
        for steps in (0, 1, max(0, distance - 1), distance, distance + 1, 4, limit):
            final = b >> steps if steps < distance else 0
            end = 4 * final + (p + steps) % 4
            oscillation = sum((wave + wave)[p:p + steps % 4])
            total = 12000 * steps + 5000 * (weight(b) - weight(final)) + oscillation
            records.append((4 * b + p, steps, end, total))
    return _case("merging phases", nxt, cost, records)


def _limits(limit):
    # One entry charge shifts a total by up to two units. Reaching
    # the neighbour below the positive maximum takes a shift of -2.
    boundary = 2**48
    nxt = (0, 1, 0, 1, 0, 1, 0, 1)
    cost = (32768, -32768, 32767, -32769, 32769, -32767, 32766, -32766)
    records = []
    for start in (3, 2, 1, 0, 5, 4, 6, 7):
        adjustment = (0, 0, -1, -1, 1, 1, -2, 2)[start]
        rate = 32768 if start % 2 == 0 else -32768
        records.append((start, 0, start, 0))
        for steps in (1, 2, boundary - 1, boundary, boundary + 1, limit):
            records.append((start, steps, start % 2, steps * rate + adjustment))
    return _case("entry offsets", nxt, cost, records)


def _long_cycle(limit):
    # Even labels run upward and odd labels run downward. Reward is
    # one plus the change in 150*p*(p-size), also at the closing edge.
    size = 6000
    ring = tuple(range(0, size, 2)) + tuple(range(size - 1, 0, -2))
    nxt = [0] * size
    cost = [0] * size
    for phase, state in enumerate(ring):
        nxt[state] = ring[(phase + 1) % size]
        cost[state] = 300 * phase - 899849
    records = []
    for p in (5999, 1, 3000, 0, 2999, 17, 5901):
        for steps in (0, 1, size - p, size - 1, size, size + 1, limit - 1, limit):
            end = (p + steps) % size
            total = steps + 150 * (end * (end - size) - p * (p - size))
            records.append((ring[p], steps, ring[end], total))
    return _case("folded long cycle", nxt, cost, records)


def cases():
    limit = 10**15
    return (_short(), _pulse(limit), _backward(limit), _twins(limit),
            _ramp(limit), _merges(limit), _limits(limit), _long_cycle(limit))
