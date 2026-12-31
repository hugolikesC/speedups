"""One-shot totals for the four fixed workshop operations."""


def _parts(data):
    orders, stock = data["orders"], data["supplies"]
    total = 0
    if len(orders) <= 2 or len(stock) <= 2:
        for model, full, quick, extra in orders:
            for key, a, b, price in stock:
                if model == key:
                    total += (full*a + quick*b + extra) * price
        return total

    # The final supply row has the highest model number.
    counts = [(0, 0, 0)] * (stock[-1][0] + 1)
    for model, full, quick, extra in orders:
        u, v, w = counts[model]
        counts[model] = (u + full, v + quick, w + extra)
    for key, a, b, price in stock:
        u, v, w = counts[key]
        total += (u*a + v*b + w) * price
    return total


def _inspection(data):
    n, initial = data["n"], data["initial"]
    # Across cohort + age < n, both coordinates sum to C(n+1,3)
    # and their product sums to C(n+1,4).
    pairs = n * (n + 1) // 2
    linear = pairs * (n - 1) // 3
    return (data["minutes"] * (initial * pairs + linear)
            + data["wear"] * (initial * linear + linear * (n - 2) // 4))


def _slats(data):
    state, days, ticks = data
    if not ticks:
        return state
    k, period = len(state) - 2, len(days)
    if period == 1 and ticks >= k:
        sent = days[0][1][-1]
        rate, _, fee = days[0][-1][-3:]
        queue = (sent,) * k
        change = sum(state[1:-1]) - k * sent
        bill = state[-1] + (ticks * sent + change) * rate + ticks * fee
        return (state[0] + change, *queue, bill)

    # Initial boards leave from the last stage first. Later completions
    # have the same rates and quantities after each schedule period.
    ready, bill = state[0], state[-1]
    queue = []
    for i in range(k):
        if i < ticks:
            row = days[i % period][-1]
            bill += state[-2-i] * row[-3] + row[-1]
            current = days[(ticks-1-i) % period][1][-1]
        else:
            current = state[1+i-ticks]
        queue.append(current)
        ready += state[i+1] - current
    if ticks > k:
        blocks, tail = divmod(ticks - k, period)
        for i, day in enumerate(days):
            row = days[(k+i) % period][-1]
            bill += (blocks + (i < tail)) * (row[-1] + row[-3] * day[1][-1])

    return (ready, *queue, bill)


def _route(data):
    nxt, costs, queries = data
    n = len(nxt)
    rank = [-1] * n
    path = [0] * n
    clock = [0] * n
    v = queries[0][0]
    total = 0
    # Take exactly n steps from any requested stop. Overwrites keep
    # the latest visit, so the final suffix is exactly one complete lap.
    for i in range(n):
        path[i] = v
        rank[v] = i
        clock[i] = total
        total += costs[v]
        v = nxt[v]
    base = rank[v]
    length = n - base
    lap = total - clock[base]
    answers = []
    for v, steps in queries:
        elapsed = 0
        i = rank[v]
        # Only the approach before the chosen start can be missing.
        while i < 0 and steps:
            elapsed += costs[v]
            v = nxt[v]
            i = rank[v]
            steps -= 1
        if steps:
            elapsed -= clock[i]
            j = i + steps
            if j >= n:
                turns, tail = divmod(j - base, length)
                elapsed += turns * lap
                j = base + tail
            elapsed += clock[j]
            v = path[j]
        answers.append((v, elapsed))
    return tuple(answers)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "walk":
            answers.append(_route(data))
        elif kind == "step":
            answers.append(_slats(data))
        elif kind == "sum":
            answers.append(_parts(data))
        elif kind == "ranges":
            answers.append(_inspection(data))
        else:
            raise ValueError("unknown operation")
    return tuple(answers)
