"""First qualifying IDs by a shrinking budget and one admission per row."""

from bisect import bisect_left
from heapq import merge
from itertools import accumulate


def _mixed(n, options, size, price, goal, cut):
    # Some optimum uses fewer than size non-base packs. Peel off the
    # compulsory base packs before exploring reachable remainders.
    largest = max(s for s, _ in options)
    fixed = max(0, (n - (size - 1) * largest + size - 1) // size)
    left = n - fixed * size
    best = cut + 1
    if left <= 0:
        return best
    prepaid = fixed * price
    states = {left: prepaid}
    for units, cost in options:
        if units <= size and cost >= price:
            continue
        if cost * size - units * price > (best - 1) * size - n * price:
            continue
        bill = prepaid + ((left - 1) // units + 1) * cost
        if bill < best:
            best = bill
            if best <= goal:
                return best
        # If a base pack no longer fits, the only other choice in a
        # two-offer menu has just been tested in full.
        if len(options) == 2 and prepaid + price >= best:
            return best
        for remaining, paid in tuple(states.items()):
            while True:
                remaining -= units
                paid += cost
                if paid >= best:
                    break
                if remaining <= 0:
                    best = paid
                    break
                if remaining * price > (best - 1 - paid) * size:
                    break
                if paid >= states.get(remaining, best):
                    break
                states[remaining] = paid
                bill = paid + ((remaining - 1) // size + 1) * price
                if bill < best:
                    best = bill
                    if best <= goal:
                        return best
            if best <= goal:
                return best
    return best


def _packs(row, caps, first, limit):
    n, options = row
    size, price = options[0]
    for units, cost in options:
        gap = cost * size - price * units
        if gap < 0 or (gap == 0 and units < size):
            size, price = units, cost
    if n * price > limit * size:
        return -1
    rank = bisect_left(caps, (n * price - 1) // size + 1, first)
    goal = caps[rank]
    upper = ((n - 1) // size + 1) * price
    if upper <= goal:
        return rank
    # Only a solution reaching a lower requested budget can improve this rank.
    cut = min(limit, caps[bisect_left(caps, upper) - 1])
    bill = _mixed(n, options, size, price, goal, cut)
    return bisect_left(caps, bill, rank)


def _roads(grid, caps, first, limit):
    height, width = len(grid), len(grid[0])
    if height == 1:
        return bisect_left(caps, sum(grid[0]), first)
    if width == 1:
        return bisect_left(caps, sum(row[0] for row in grid), first)
    # Charge both endpoints and one per interior cell.
    floor = height + width - 3 + grid[0][0] + grid[-1][-1]
    if floor > limit:
        return -1
    low = floor + min(grid[0][1], grid[1][0]) - 1
    if height + width == 4:
        return bisect_left(caps, low, first)
    low += min(grid[-1][-2], grid[-2][-1]) - 1
    if low > limit:
        return -1
    rank = bisect_left(caps, low, first)
    # Try a feasible path under the very first possible cap. Only pay
    # for a full minimum if this particular witness fails.
    slack = caps[rank] - floor
    i = j = 0
    while i < height - 1 and j < width - 1:
        down, right = grid[i + 1][j], grid[i][j + 1]
        if down < right:
            i += 1
            slack -= down - 1
        else:
            j += 1
            slack -= right - 1
        if slack < 0:
            break
    else:
        if i == height - 1:
            slack -= sum(grid[i][j+1:-1]) - (width - j - 2)
        else:
            for r in range(i + 1, height - 1):
                slack -= grid[r][j] - 1
        if slack >= 0:
            return rank

    dp = list(accumulate(grid[0]))
    for row in grid[1:]:
        left = dp[0] + row[0]
        dp[0] = left
        for col in range(1, width):
            above = dp[col]
            left = row[col] + (above if above < left else left)
            dp[col] = left
    return bisect_left(caps, dp[-1], rank)


def _text(row, caps, first, limit):
    width, text = row
    n = len(text)
    if n <= width:
        return first
    full = width + 1
    low = n // full + 1
    if low > limit:
        return -1
    rank = bisect_left(caps, low, first)
    cap = caps[rank]
    least = width - 11
    # Track the gap to a guaranteed fit and room before guaranteed failure.
    gap = n - width - (cap - 1) * least
    if gap <= 0:
        return rank
    room = cap * full - n
    start = 0
    find = text.rfind
    while gap > 0:
        end = start + full
        start = find(" ", start, end) + 1
        waste = end - start
        gap -= 12 - waste
        room -= waste
        if room <= 0:
            if cap == limit:
                return -1
            rank += 1
            change = caps[rank] - cap
            cap = caps[rank]
            room += change * full
            gap -= change * least
    return rank


def _uneven(caps, bins, needs):
    # Visits are ordered by ID. When inserting by (rank, ID), the nearest
    # earlier ID with no larger rank will be the insertion predecessor.
    links = {i: r for r, run in enumerate(bins) for i in run}
    stack = [(-1, -1)]
    for i in merge(*bins):
        r = links[i]
        while stack[-1][0] > r:
            stack.pop()
        links[i] = stack[-1][1]
        stack.append((r, i))

    # A node's predecessor slot becomes its successor slot on insertion.
    links[-1] = None
    answers = {}
    for cap, run in zip(caps, bins):
        for i in run:
            prev = links[i]
            links[i] = links[prev]
            links[prev] = i
        ids = []
        i = links[-1]
        quota = needs[cap]
        while i is not None and len(ids) < quota:
            ids.append(i)
            i = links[i]
        answers[cap] = tuple(ids)
    return answers


def _assemble(caps, bins, needs):
    # Avoid repeatedly copying a long tail just to answer tiny requests.
    ceiling = max(needs.values())
    total = excess = 0
    for cap, run in zip(caps, bins):
        if run:
            total += len(run)
            excess += max(0, min(total, ceiling) - needs[cap])
    if excess > total:
        return _uneven(caps, bins, needs)

    # Each nonempty bin adds one sorted run. Empty bins reuse the prefix.
    answers = {}
    merged = []
    prefix = ()
    for cap, run in zip(caps, bins):
        if run:
            merged.extend(run)
            merged.sort()
            del merged[ceiling:]
            prefix = tuple(merged)
        answers[cap] = prefix[:needs[cap]]
    return answers


def improved(payload):
    kind, rows, requests = payload
    needs = {}
    for cap, quota in requests:
        if cap > 0 and quota > needs.get(cap, 0):
            needs[cap] = quota
    if not needs or not rows:
        return ((),) * len(requests)

    rank = {"packs": _packs, "roads": _roads, "text": _text}[kind]
    caps = sorted(needs)
    bins = [[] for _ in caps]
    top = len(caps) - 1
    limit = caps[top]
    quota = needs[limit]
    first = closed = live = 0
    for i, row in enumerate(rows):
        r = rank(row, caps, first, limit)
        if r < 0 or r > top:
            continue
        bins[r].append(i)
        live += 1
        # Drop each retired top budget's exclusive arrivals.
        while live >= quota:
            live -= len(bins[top])
            top -= 1
            if top < 0:
                break
            limit = caps[top]
            quota = needs[limit]
        if top < 0:
            break
        # A closed low prefix no longer needs fine-grained classification.
        # The top is still unfilled, so it stops the loop below.
        if r == first:
            while closed + len(bins[first]) >= needs[caps[first]]:
                closed += len(bins[first])
                first += 1

    answers = _assemble(caps, bins, needs)
    return tuple(answers.get(cap, ())[:quota] for cap, quota in requests)
