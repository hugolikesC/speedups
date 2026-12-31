"""Forecast service drift for espresso tastings with staggered menu offers."""

from bisect import bisect_left


def generate(seed, n, m, horizon):
    """Create repeating service plans and requests for completed drink counts."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported number of offers, forecasts or drinks")

    mask = (1 << 64) - 1
    value = (0 if seed is None else seed) & mask

    def pick(width):
        nonlocal value
        value = (6364136223846793005 * value + 1442695040888963407) & mask
        return (value * width) >> 64

    # Base preparation seconds. Each board favors a different drink mix.
    espresso = (26, 27, 28, 32, 35, 42)
    milk = (35, 42, 44, 46, 49, 54)
    special = (32, 44, 49, 51, 55, 60)
    plans = []
    nxt = []
    cost = []
    while len(nxt) < n:
        first = len(nxt)
        boards = (espresso, milk, special)[:2 + pick(2)]
        lanes = len(boards)
        waves = (16, 24, 30, 40, 60, 90, 120)[pick(7)]
        count = min(n - first, lanes * waves)
        target = (44000, 48000, 50000, 54000, 58000)[pick(5)]
        phase = []
        spacing = 0
        for _ in boards:
            phase.append(spacing)
            spacing += 9500 + 500 * pick(13)
        # Unused positions in a short final wave stay idle until restart.
        period = ((count + lanes - 1) // lanes) * spacing
        times = [(i // lanes) * spacing + phase[i % lanes] for i in range(count)]
        for i, start in enumerate(times):
            menu = boards[i % lanes]
            ready = start + 1000 * menu[pick(len(menu))] + 250 * pick(33)
            turns, within = divmod(ready, period)
            j = bisect_left(times, within)
            if j == count:
                turns += 1
                j = 0
            nxt.append(first + j)
            cost.append(turns * period + times[j] - start - target)
        plans.append((first, count, lanes))

    # Opening checks and mid-service restarts cluster by service plan.
    starts = []
    for i in range(m):
        if i == 0 or pick(6) == 0:
            first, count, lanes = plans[pick(len(plans))]
            launch = first + pick(min(count, lanes))
        else:
            kind = pick(8)
            if kind < 4:
                launch = first + lanes * pick((count + lanes - 1) // lanes)
            elif kind < 7:
                launch = first + pick(count)
            # Otherwise repeat the previous start for another forecast.
        starts.append(launch)

    low = horizon // 2
    queries = tuple(
        (x, horizon if i == 0 else low + pick(horizon - low + 1))
        for i, x in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Charge one interval per drink, including the wait for the next offer."""
    replies = []
    append = replies.append
    for offer, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[offer]
            offer = nxt[offer]
        append((offer, drift))
    return tuple(replies)
