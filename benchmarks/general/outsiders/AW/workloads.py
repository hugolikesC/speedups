"""Screen two-belt packing batches against cumulative tray occupancy limits."""

from random import Random


def label():
    return (
        "Shortlists of packing batches from two belts with local arrival delays",
        "Backlog review after independent reordering on both belts",
    )


def _grid(a, b):
    """Each order has one carton on each belt. A set bit means one carton seen."""
    right = [0]
    for order in b:
        right.append(right[-1] | (1 << order))
    left = 0
    rows = [tuple(range(1, len(b) + 2))]
    for order in a:
        left |= 1 << order
        rows.append(tuple(1 + (left ^ mask).bit_count() for mask in right))
    return tuple(rows)


def cases(seed):
    random = Random(seed).random

    def pick(limit):
        return int(random() * limit)

    def belt(n, backlog):
        # Orders enter together on both belts. Transit delays are independent.
        if backlog:
            return tuple(sorted(range(n), key=lambda _: random()))
        return tuple(sorted(range(n), key=lambda i: i + 4 * random()))

    def batches(backlog):
        rows = []
        for _ in range(36):
            n = 6 + pick(8)
            rows.append(_grid(belt(n, backlog), belt(n, backlog)))
        return tuple(rows)

    def queries(levels, size, span):
        return tuple((levels[pick(len(levels))], size + pick(span)) for _ in range(24))

    return {
        "ordinary": ("roads", batches(False), queries((30, 40, 50, 60, 75), 2, 5)),
        "adverse": ("roads", batches(True), queries((45, 60, 75, 90, 105, 120), 18, 19)),
    }


def _segment(grid, start, stop):
    """Cheapest cost inside the square, excluding its starting cell."""
    dp = [0]
    for j in range(start + 1, stop + 1):
        dp.append(dp[-1] + grid[start][j])
    for i in range(start + 1, stop + 1):
        row = grid[i]
        prev = dp[0] + row[start]
        dp[0] = prev
        for j in range(1, len(dp)):
            up = dp[j]
            prev = row[start + j] + (prev if prev < up else up)
            dp[j] = prev
    return dp[-1]


def _score(grid, cap):
    """Exact for eligible paired manifests. Any value above cap rejects the row."""
    n = len(grid) - 1
    if 3 * n + 1 > cap:
        return cap + 1
    start = 0
    total = 1
    for stop in range(1, n + 1):
        if grid[stop][stop] != 1:
            continue
        # Equal prefix sets separate complete, independent groups of orders.
        size = stop - start
        if size == 1:
            total += 3
        elif size == 2:
            total += 8
        else:
            # Odd interior steps need at least one open tray, even ones two.
            if total + 5 * size - 2 + 3 * (n - stop) > cap:
                return cap + 1
            total += _segment(grid, start, stop)
        start = stop
    return total


def special(payload):
    """Use empty-tray boundaries, then narrow the eligible prefix by budget."""
    _, grids, requests = payload
    needs = {}
    for cap, k in requests:
        if k > needs.get(cap, 0):
            needs[cap] = k
    pending = enumerate(grids)
    retained = []
    answers = {}
    for cap in sorted(needs, reverse=True):
        count = needs[cap]
        retained = [pair for pair in retained if pair[1] <= cap]
        if len(retained) < count:
            for i, grid in pending:
                score = _score(grid, cap)
                if score <= cap:
                    retained.append((i, score))
                    if len(retained) == count:
                        break
        answers[cap] = tuple(i for i, _ in retained[:count])
    return tuple(answers[cap][:k] if k else () for cap, k in requests)
