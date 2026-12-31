"""Deterministic walks with equally deep but distinct branch positions."""


def _orbit(nxt, cost, start, steps):
    """Use a query's own first repeated state to remove complete turns."""
    seen = {}
    path = []
    prefix = [0]
    state = start
    while len(path) < steps and state not in seen:
        seen[state] = len(path)
        path.append(state)
        prefix.append(prefix[-1] + cost[state])
        state = nxt[state]
    if len(path) == steps:
        return state, prefix[-1]
    entry = seen[state]
    turns, extra = divmod(steps - entry, len(path) - entry)
    lap = prefix[-1] - prefix[entry]
    return path[entry + extra], prefix[entry + extra] + turns * lap


def _case(label, nxt, cost, queries):
    edges = tuple(nxt)
    weights = tuple(cost)
    requests = tuple(queries)
    answers = tuple(_orbit(edges, weights, s, k) for s, k in requests)
    return label, edges, weights, requests, answers


def _arm(nxt, cost, junction, fees):
    """Append states from the junction outwards, nearest first."""
    arm = []
    for fee in fees:
        arm.append(len(nxt))
        nxt.append(junction)
        cost.append(fee)
        junction = arm[-1]
    return arm


def _siblings():
    # The first two costs on both approaches agree. The final costs differ.
    nxt = (0, 0, 0, 1, 2, 3, 4)
    cost = (5, 11, -8, 3, 3, -2, -2)
    queries = ((5, 1), (6, 1), (5, 2), (6, 2), (6, 0), (5, 3), (6, 3), (5, 1))
    answers = ((3, -2), (4, -2), (1, 1), (2, 1), (6, 0), (0, 12), (0, -7), (3, -2))
    return "Equal costs before merge", nxt, cost, queries, answers


def _gates():
    # Each gate is reached after exactly 17 charged positions. The first
    # cycle cost belongs to step 18, and a full turn ends at step 22.
    nxt = [2, 3, 4, 0, 1]
    cost = [1000000, -23, 11, 0, -7]
    starts = [_arm(nxt, cost, gate, range(-8, 9))[-1] for gate in (0, 3, 4)]
    stops = (16, 17, 18, 21, 22, 23, 0, 10**15 - 1, 10**15, 17)
    return _case("Three gates on one cycle", nxt, cost,
                 ((s, k) for k in stops for s in starts))


def _binary_tree():
    # Eight generations, with a permutation separating node IDs from depths.
    # Every state in a generation has the same cost.
    n = 511
    ids = list(range(1, n, 2)) + list(range(n - 1, -1, -2))
    nxt = [0] * n
    cost = [0] * n
    for i, state in enumerate(ids):
        nxt[state] = ids[(i - 1) // 2] if i else state
        level = (i + 1).bit_length() - 1
        cost[state] = level if level & 1 else -level
    leaves = (255, 256, 270, 311, 391, 452, 509, 510)
    requests = [(ids[i], k) for k in (5, 0, 4, 6, 7, 8, 10**15) for i in leaves]
    return _case("Permuted tree levels", nxt, cost, requests)


def _junctions():
    # Four side paths all reach depth 23 but join the main path at
    # different depths. Each final arm starts at depth 30. Processing a
    # shallower junction first can overwrite a deeper sibling's ancestors.
    nxt = [1, 2, 0]
    cost = [18, -25, 7]
    stem = _arm(nxt, cost, 0, range(1, 21))
    branches = []
    leaves = []
    for depth in (5, 9, 13, 17):
        fees = (-(100 * depth + i) for i in range(23 - depth))
        branch = _arm(nxt, cost, stem[depth - 1], fees)
        branches.append(branch[-1])
        leaves.append(_arm(nxt, cost, branch[-3], range(depth, depth + 9))[-1])
    requests = [(s, 10**15) for s in (0, stem[-1], *branches, *leaves)]
    for target in (1, 4, 5, 8, 9, 12, 13, 16, 17, 20, 21, 22, 29):
        requests.extend((s, 30 - target) for s in leaves)
    requests.extend((requests[11], requests[10]))
    return _case("Staggered interior junctions", nxt, cost, requests)


def _long_arms():
    nxt = [1, 2, 0]
    cost = [-1000000, -999999, -500001]
    stem = _arm(nxt, cost, 2, range(-32, 32))
    positive = _arm(nxt, cost, stem[-1], (1000000, -1000000) * 1400)
    negative = _arm(nxt, cost, stem[-1], (-1000000, 1000000) * 1400)
    # The two sums cancel independently after 2800 steps. Another 64
    # steps reach cycle state 2, before any cycle cost has been incurred.
    starts = (positive[-1], negative[-1])
    stops = (10**15, 1, 2, 2799, 2800, 2801, 2863, 2864, 2865, 2867, 10**15 - 1)
    return _case("Long mirrored approaches", nxt, cost,
                 ((s, k) for k in stops for s in starts))


def _components():
    nxt, cost, starts = [], [], []
    cycles = ((1000000,), (-1000000, 4), (13, -9, -4), (-11, 0, 7, 15))
    for ring in cycles:
        first = len(nxt)
        nxt.extend(range(first + 1, first + len(ring)))
        nxt.append(first)
        cost.extend(ring)
        for gate in (first, first + len(ring) - 1):
            starts.append(_arm(nxt, cost, gate, (1, -1) * 6)[-1])
    return _case("Separate equal depth clocks", nxt, cost,
                 ((s, k) for k in (11, 12, 13, 16, 10**15, 10**15 - 3, 5) for s in starts))


def _sparse():
    # Six actual transitions across a catalogue of 256 independent hubs.
    nxt, cost = [], []
    for hub in range(256):
        base = 16 * hub
        nxt.extend((base + 1, base))
        nxt.extend([base] * 7 + [base + 1] * 7)
        cost.extend((hub + 1, -hub))
        cost.extend(range(-7, 7))
    queries = ((4095, 0), (2102, 1), (2, 1), (4095, 3), (2, 1))
    return _case("Six moves across many hubs", nxt, cost, queries)


def _squares():
    # Different starting depths reach the same requested depth. Odd
    # charges telescope to the signed difference of the two squared depths.
    nxt, cost = [0], [0]
    lanes = []
    for sign in (1, -1, 1):
        fees = (sign * (2 * d - 1) for d in range(1, 43))
        lanes.append((sign, [0] + _arm(nxt, cost, 0, fees)))
    queries, answers = [], []
    for level in (0, 1, 4, 7):
        for height in (8, 16, 27, 42):
            for sign, lane in lanes:
                queries.append((lane[height], height - level))
                answers.append((lane[level], sign * (height * height - level * level)))
    for sign, lane in lanes:
        queries.extend(((lane[42], 10**15), (lane[8], 0)))
        answers.extend(((0, sign * 42 * 42), (lane[8], 0)))
    return "Rebased square differences", tuple(nxt), tuple(cost), tuple(queries), tuple(answers)


def cases():
    return (_siblings(), _gates(), _binary_tree(), _junctions(), _long_arms(),
            _components(), _sparse(), _squares())
