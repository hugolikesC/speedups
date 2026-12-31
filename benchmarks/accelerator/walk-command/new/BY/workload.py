"""Schedule variance at bookbinding station handoffs."""


def generate(seed, n, m, horizon):
    """Return a fixed bindery plan, signed milliseconds and ordered forecasts."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported report size")

    # A fixed integer recurrence advances once regardless of the draw's range.
    state = (104729 * seed + 1723) % 2147483646 + 1

    def draw(size):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * size // 2147483647

    # Gather, staple, mill, glue, cover, press, trim, pack, sew, inspect.
    standard_ms = (900, 650, 450, 950, 1800, 4400, 700, 400, 2600, 1000)
    routes = ((0, 1, 6, 7), (0, 2, 3, 4, 5, 6, 7), (0, 8, 3, 6, 4, 5, 7))
    list_sizes = (1, 2, 3, 4, 6, 8, 12, 24, 48, 96)
    quantities = (12, 24, 36, 48, 72)
    stations = [[] for _ in standard_ms]
    releases = []
    follow = list(range(1, n + 1))
    variance = []
    while len(variance) < n:
        route = routes[draw(len(routes))]
        pace = draw(81) - 40
        titles = list_sizes[draw(len(list_sizes))]
        # A normal production list repeats. Rush and reprint queues feed
        # back into that list at the next scheduled title.
        queues = (titles, draw(titles // 2 + 2), draw(titles // 3 + 1))
        regular = []
        for lane, count in enumerate(queues):
            if not count or len(variance) == n:
                continue
            for _ in range(count):
                start = len(variance)
                releases.append(start)
                if lane == 0:
                    regular.append(start)
                copies = quantities[draw(len(quantities))]
                bias = pace + draw(61) - 30
                operations = route if draw(4) else route[:-1] + (9, 7)
                recorded = min(len(operations), n - start)
                for i in range(recorded):
                    station = operations[i]
                    stations[station].append(len(variance))
                    duration = standard_ms[station]
                    # A short final record rolls up all remaining operations.
                    if i + 1 == recorded < len(operations):
                        duration += sum(standard_ms[s] for s in operations[recorded:])
                    drift = duration * copies * (bias + draw(51) - 25) // 1000
                    if draw(45) == 0:
                        drift += 1000 * (8 + draw(13))
                    variance.append(drift)
                if len(variance) == n:
                    break
            follow[len(variance)-1] = (
                regular[0] if lane == 0 else regular[draw(len(regular))]
            )

    # The report groups checkpoints by workstation.
    order = [old for group in stations for old in group]
    number = [0] * n
    for new, old in enumerate(order):
        number[old] = new
    nxt = tuple(number[follow[old]] for old in order)
    cost = tuple(variance[old] for old in order)
    low = horizon // 2
    queries = []
    for i in range(m):
        if not i or draw(5):
            start = number[releases[draw(len(releases))]] if draw(2) else draw(n)
        steps = horizon if not i else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return nxt, cost, tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for position, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[position]
            position = nxt[position]
        append((position, total))
    return tuple(answers)
