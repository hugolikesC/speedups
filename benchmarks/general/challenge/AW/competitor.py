"""Batch threshold queries by minimum accepted rank in a shrinking cutoff list."""

from bisect import bisect_left
from itertools import accumulate, compress, islice


def _cover(need, options, ceiling):
    """Minimum cover cost truncated at ceiling. Only reachable amounts propagate."""
    # Enumerate the quantities of large packs. The smallest pack can always
    # finish a remainder in one arithmetic operation.
    (unit, price), *larger = sorted(options)
    left = {need: 0}
    for size, cost in reversed(larger):
        for amount, paid in tuple(left.items()):
            amount -= size
            paid += cost
            while paid < ceiling:
                if amount <= 0:
                    ceiling = paid
                    break
                if paid >= left.get(amount, ceiling):
                    break
                left[amount] = paid
                amount -= size
                paid += cost
    for amount, paid in left.items():
        total = paid + ((amount + unit - 1) // unit) * price
        if total < ceiling:
            ceiling = total
    return ceiling


def _packs(row, active):
    need, options = row
    limit = active[-1][0]
    low = high = limit + 1
    for size, price in options:
        # Skip a pure option that cannot meet even the largest budget.
        # All options still participate in mixed purchases below.
        if need * price <= limit * size:
            lower = (need * price - 1) // size + 1
            upper = ((need - 1) // size + 1) * price
            if lower < low:
                low = lower
            if upper < high:
                high = upper
    if low > limit:
        return len(active)
    r = bisect_left(active, (low,))
    if active[r][0] >= high:
        return r
    return bisect_left(active, (_cover(need, options, high),), r)


def _roads(grid, active):
    h, w = len(grid), len(grid[0])
    if h == 1:
        return bisect_left(active, (sum(grid[0]),))
    if w == 1:
        return bisect_left(active, (sum(line[0] for line in grid),))
    # Endpoints are compulsory. For longer paths, the first and last
    # interior cells are on distinct diagonals so both minima must be paid.
    limit = active[-1][0]
    floor = h + w - 3 + grid[0][0] + grid[-1][-1]
    if floor > limit:
        return len(active)
    if h + w > 4:
        floor += min(grid[0][1], grid[1][0]) + min(grid[-1][-2], grid[-2][-1]) - 2
        if floor > limit:
            return len(active)

    dp = list(accumulate(grid[0]))
    for line in grid[1:]:
        left = dp[0] + line[0]
        dp[0] = left
        for col in range(1, w):
            above = dp[col]
            left = line[col] + (left if left < above else above)
            dp[col] = left
    return bisect_left(active, (dp[-1],))


def _lines(row):
    width, text = row
    n = len(text)
    if n <= width:
        return 1
    if n <= 2 * width - 11:
        return 2
    # A valid word always fits after a break. The rightmost allowed space
    # is therefore on the current line, even without a separate start bound.
    find = text.rfind
    stop = width + 1
    increment = width + 2
    used = 1
    while stop <= n:
        stop = find(" ", 0, stop) + increment
        used += 1
    return used


def _text(row, active):
    width, text = row
    n = len(text)
    low = n // (width + 1) + 1
    if low > active[-1][0]:
        return len(active)
    r = bisect_left(active, (low,))
    # Reserve a full final line. Each earlier line consumes at least
    # width - 11 characters including its discarded separator.
    if n <= width + (active[r][0] - 1) * (width - 11):
        return r
    return bisect_left(active, (_lines(row),), r)


def competitor(payload):
    kind, rows, requests = payload
    quotas = {}
    for cap, k in requests:
        if k > quotas.get(cap, 0):
            quotas[cap] = k
    if not quotas:
        return ((),) * len(requests)

    if kind == "text" and 2 * sum(quotas.values()) >= len(rows) * len(quotas):
        # Cheap scores and large prefixes favor C-level filtering.
        costs = tuple(map(_lines, rows))
        positions = range(len(rows))
        answers = {cap: tuple(islice(compress(positions, map(cap.__ge__, costs)),
                                     min(k, len(rows)))) for cap, k in quotas.items()}
    else:
        rank = {"packs": _packs, "roads": _roads, "text": _text}[kind]
        active = sorted((cap, k, []) for cap, k in quotas.items())
        answers = {}
        for i, row in enumerate(rows):
            start = rank(row, active)
            j = len(active) - 1
            while j >= start:
                cap, k, ids = active[j]
                ids.append(i)
                if len(ids) == k:
                    answers[cap] = tuple(ids)
                    active.pop(j)
                j -= 1
            if not active:
                break
        for cap, _, ids in active:
            answers[cap] = tuple(ids)
    return tuple(answers[cap][:k] if k else () for cap, k in requests)
