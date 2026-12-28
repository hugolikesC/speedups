"""Exact batch pricing by rational support queries and structural reductions."""

from bisect import bisect_right
from itertools import accumulate


def _routes(rows):
    def solve(scale, charge):
        dp = [0]
        for edges in rows:
            best = None
            for source, cost in edges:
                value = dp[source] + scale * cost
                if best is None or value < best:
                    best = value
            dp.append(best + charge)
        return dp[-1]
    return solve


def _bookings(jobs):
    ends = [end for _, end, _ in jobs]
    links = [(bisect_right(ends, start), reward) for start, _, reward in jobs]

    def solve(scale, charge):
        dp = [0]
        best = 0
        for prev, reward in links:
            candidate = dp[prev] + charge - reward * scale
            if candidate < best:
                best = candidate
            dp.append(best)
        return best
    return solve


def _tree(parents, costs):
    def solve(scale, charge):
        # Removing an independent set from the full tree leaves a cover.
        gain = [scale * cost + charge for cost in costs]
        total = sum(gain)
        for i in range(len(parents), 0, -1):
            value = gain[i]
            if value > 0:
                gain[parents[i - 1]] -= value
                total -= value
        return total - max(0, gain[0])
    return solve


def _support(solve, units, fees):
    """Minimize scaled cost, using the low digit to minimize the unit count."""
    radix = units + 1

    def line(p, q):
        value, count = divmod(solve(q * radix, p * radix + 1), radix)
        return (value - p * count) // q, count

    low, high = min(fees), max(fees)
    first = line(low, 1)
    if low == high:
        a, b = first
        return ((a + b * low, b),) * len(fees)
    last = line(high, 1)
    if first[1] == last[1]:
        a, b = first
        return tuple((a + b * x, b) for x in fees)

    # Explore the lower envelope from left to right. At a rational crossing,
    # a new winner is a strictly intermediate slope. Otherwise the two
    # known lines themselves certify the entire intervening segment.
    lines = [first]
    starts = []
    pending = [last]
    budget = len(fees) - 2
    while pending:
        a, b = lines[-1]
        c, d = pending[-1]
        p, q = c - a, b - d
        if q > 1:
            if not budget:
                # A sparse grid may skip many real-valued winners.
                known = {low: first, high: last}
                for x in fees:
                    if x not in known:
                        known[x] = line(x, 1)
                quotes = {x: (u + v * x, v) for x, (u, v) in known.items()}
                return tuple(map(quotes.__getitem__, fees))
            budget -= 1
            mid = line(p, q)
            if mid[1] != d:
                pending.append(mid)
                continue
        starts.append(-(-p // q))
        lines.append(pending.pop())

    answers = []
    for x in fees:
        a, b = lines[bisect_right(starts, x)]
        answers.append((a + b * x, b))
    return tuple(answers)


def _shallow(parents, costs, fees):
    """Positive or zero site costs and depth at most two, else decline."""
    if min(costs) < 0:
        return None
    n = len(costs)
    count = [0] * n
    subtotal = [0] * n
    chosen_base, chosen_units = costs[0], 1
    skipped_base = skipped_units = 0
    events = []
    for i in range(n - 1, 0, -1):
        parent = parents[i - 1]
        if parent:
            if count[i]:
                return None
            subtotal[parent] += costs[i]
            count[parent] += 1
            continue
        price = costs[i]
        skipped_base += price
        skipped_units += 1
        leaves = count[i]
        if not leaves:
            continue
        # With the root selected, buy the junction or all its leaves.
        difference = price - subtotal[i]
        if difference <= 0 or leaves == 1:
            chosen_base += min(price, subtotal[i])
            chosen_units += 1
        else:
            saving = leaves - 1
            events.append(((difference + saving - 1) // saving, difference, saving))
            chosen_base += subtotal[i]
            chosen_units += leaves

    cutoffs = []
    options = [(chosen_base, chosen_units)]
    for x, extra, fewer in sorted(events):
        chosen_base += extra
        chosen_units -= fewer
        cutoffs.append(x)
        options.append((chosen_base, chosen_units))
    result = []
    for fee in fees:
        a, b = options[bisect_right(cutoffs, fee)]
        take, skip = a + fee * b, skipped_base + fee * skipped_units
        if take < skip or (take == skip and b < skipped_units):
            result.append((take, b))
        else:
            result.append((skip, skipped_units))
    return tuple(result)


def _disjoint(jobs, fees):
    rewards = sorted(reward for _, _, reward in jobs)
    sums = list(accumulate(rewards, initial=0))
    total = sums[-1]
    n = len(jobs)
    result = []
    for x in fees:
        i = bisect_right(rewards, x)
        count = n - i
        result.append((x * count + sums[i] - total, count))
    return tuple(result)


def competitor(payload):
    kind, data, fees = payload
    if not fees:
        return ()
    if kind == "route":
        return _support(_routes(data), len(data), fees)
    if kind == "cover":
        parents, costs = data
        result = _shallow(parents, costs, fees)
        if result is not None:
            return result
        return _support(_tree(parents, costs), len(costs), fees)
    if kind == "book":
        if all(data[i - 1][1] <= data[i][0] for i in range(1, len(data))):
            return _disjoint(data, fees)
        return _support(_bookings(data), len(data), fees)
    raise ValueError("unknown job")
