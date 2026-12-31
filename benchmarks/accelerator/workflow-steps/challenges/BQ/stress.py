"""Walks where the end of a zero-sum lap is not the first zero prefix."""


def _heights(label, nxt, heights, queries, endpoints):
    # Every edge pays a height difference. The intermediate heights
    # cancel, leaving only the initial and final heights.
    cost = tuple(heights[dest] - heights[src] for src, dest in enumerate(nxt))
    answers = tuple((dest, heights[dest] - heights[start])
                    for (start, _), dest in zip(queries, endpoints))
    return label, nxt, cost, queries, answers


def cases():
    h = 10**15
    jobs = []

    # One direct lookup costs less work than discovering the full ring.
    jobs.append(("single departure", (3, 2, 0, 1), (41, -7, -22, -12),
                 ((3, 1),), ((1, -12),)))

    # At the maximum horizon the two legs cancel. One fewer step
    # leaves the full signed cost of the departure state.
    cost = (1_000_000, -1_000_000)
    queries = ((1, 0), (0, h), (0, h - 1), (1, h - 1), (0, 1),
               (1, 2), (1, h), (0, h - 1), (1, 1))
    expected = tuple((1 - s, cost[s]) if k % 2 else (s, 0) for s, k in queries)
    jobs.append(("odd residual", (1, 0), cost, queries, expected))

    # The ring visits height zero four times before returning to page 3.
    order = (3, 7, 0, 5, 2, 6, 1, 4)
    heights = (0, 0, -9, 0, 21, -13, 0, 7)
    nxt = (5, 4, 6, 7, 3, 2, 1, 0)
    trials = [(p, k) for k in (0, 1, 2, 5, 6, 7, 8, 9, h - 1, h, h - 3)
              for p in (0, 4, 6, 2)]
    queries = tuple((order[p], k) for p, k in trials)
    ends = tuple(order[(p + k) % 8] for p, k in trials)
    jobs.append(_heights("early zero prefixes", nxt, heights, queries, ends))

    # Position four is the first cycle state. Reaching it does not
    # yet charge its outgoing edge.
    nxt = (1, 2, 3, 4, 5, 6, 7, 4)
    heights = (0, 4, -8, 1, 8, 58, -22, -12)
    queries = tuple((s, k) for s in (0, 3, 1, 4)
                    for k in (0, 1, 2, 3, 4, 5, 7, 8, 9, h - 1, h))
    ends = tuple(s + k if s + k < 4 else 4 + (s + k - 4) % 4 for s, k in queries)
    jobs.append(_heights("first cycle edge", nxt, heights, queries, ends))

    # Two groups of branches meet the same circuit at different phases.
    nxt = (1, 2, 3, 4, 0, 1, 3, 5, 5, 6, 8, 8, 7, 9, 10)
    heights = (0, 6, 2, 9, -3, 46, -20, -2, 1, 46, 29, 6, 13, -19, -7)
    paths = ((14, 10, 8, 5, 1), (13, 9, 6, 3), (11, 8, 5, 1),
             (12, 7, 5, 1), (8, 5, 1), (9, 6, 3))
    trials = [(path, k) for k in (h, 0, 2, 1, 3, 4, 5, h - 2, h - 5, h)
              for path in paths]
    queries = tuple((path[0], k) for path, k in trials)
    ends = tuple(path[k] if k < len(path) else (path[-1] + k - len(path) + 1) % 5
                 for path, k in trials)
    jobs.append(_heights("merging phases", nxt, heights, queries, ends))

    # The numbered descent has 3073 edges and meets the ring at phase 4.
    height = (0, -993000, 7, 123456, -87654, 615000, 81)
    length = 3073
    nxt = (1, 2, 3, 4, 5, 6, 0, 4) + tuple(range(7, 6 + length))
    cost = tuple(height[nxt[j]] - height[j] for j in range(7)) + (1_000_000,) * length
    trials = [(d, k) for d in (length, 1, 2049, 77, length - 1)
              for k in (0, 1, d - 1, d, d + 1, d + 6, d + 7, d + 8, h - 1, h)]
    queries = tuple((6 + d, k) for d, k in trials)
    results = []
    for d, k in trials:
        if k < d:
            results.append((6 + d - k, 1_000_000 * k))
        else:
            dest = (4 + k - d) % 7
            results.append((dest, 1_000_000 * d + height[dest] - height[4]))
    jobs.append(("long descent", nxt, cost, queries, tuple(results)))

    # The full lap is free, but one half exceeds signed 32-bit range.
    half = 2503
    size = 2 * half
    order = tuple(j // 2 if j % 2 == 0 else size - 1 - j // 2 for j in range(size))
    nxt, heights = [0] * size, [0] * size
    for p, state in enumerate(order):
        nxt[state] = order[(p + 1) % size]
        heights[state] = 1_000_000 * min(p, size - p)
    trials = [(p, k) for p in (0, half + 1, half, half - 1, size - 1)
              for k in (0, 1, half - 1, half, half + 1, size - 1, size, size + 1, h, h - 1)]
    queries = tuple((order[p], k) for p, k in trials)
    ends = tuple(order[(p + k) % size] for p, k in trials)
    jobs.append(_heights("wide triangular crest", tuple(nxt), heights, queries, ends))

    # Three disjoint rings share the first two costs. The closing edge
    # adds zero, one or minus one to the net lap. Two states stay put.
    nxt = (1, 2, 0, 4, 5, 3, 7, 8, 6, 9, 10)
    cost = (17, -29, 12, 17, -29, 13, 17, -29, 11, -1_000_000, 0)
    queries = tuple((s, k) for k in (h, 1, 0, h - 1, 3)
                    for s in (1, 8, 9, 5, 2, 3, 6, 0, 7, 10, 4))
    result = []
    partial = (0, 17, -12)
    for s, k in queries:
        if s >= 9:
            result.append((s, k * cost[s]))
        else:
            group, phase = divmod(s, 3)
            turns, end = divmod(phase + k, 3)
            drift = (0, 1, -1)[group]
            result.append((3 * group + end, turns * drift + partial[end] - partial[phase]))
    jobs.append(("one unit of drift", nxt, cost, queries, tuple(result)))
    return tuple(jobs)
