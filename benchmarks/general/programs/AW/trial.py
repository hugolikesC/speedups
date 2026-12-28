"""Batch first-fit lists under several budget limits."""

from bisect import bisect_left
from itertools import islice
from random import Random


def label():
    return ("Supplier offers that cover an order within a purchase budget",
            "Monotone grid deliveries within a travel time limit",
            "Descriptions that fit a given number of display lines",
            "Short display text with nearly exhaustive listing requests")


def _buy(row):
    need, packs = row
    best = [0]
    for units in range(1, need + 1):
        value = None
        for size, price in packs:
            candidate = price if size >= units else price + best[units - size]
            if value is None or candidate < value:
                value = candidate
        best.append(value)
    return best[-1]


def _buy_bounds(row):
    need, packs = row
    low = high = None
    for size, price in packs:
        rounded = (need * price + size - 1) // size
        whole = ((need + size - 1) // size) * price
        if low is None or rounded < low:
            low = rounded
        if high is None or whole < high:
            high = whole
    return low, high


def _travel(grid):
    dp = []
    total = 0
    for toll in grid[0]:
        total += toll
        dp.append(total)
    for line in grid[1:]:
        dp[0] += line[0]
        for j in range(1, len(line)):
            left, up = dp[j-1], dp[j]
            dp[j] = line[j] + (left if left < up else up)
    return dp[-1]


def _travel_bounds(grid):
    # Every path visits h+w-1 cells. Either perimeter route is feasible.
    a = sum(grid[0]) - grid[0][-1]
    b = sum(grid[-1]) - grid[-1][0]
    for row in grid:
        a += row[-1]
        b += row[0]
    return len(grid) + len(grid[0]) - 1, min(a, b)


def _lines(row):
    width, text = row
    start, count = 0, 1
    while start + width < len(text):
        start = text.rfind(" ", start, start + width + 1) + 1
        count += 1
    return count


def _line_bounds(row):
    width, text = row
    # Charge one space after every word. A nonfinal line leaves <=12 unused.
    return len(text) // (width + 1) + 1, len(text) // (width - 11) + 1


def _operations(kind):
    if kind == "packs":
        return _buy, _buy_bounds
    if kind == "roads":
        return _travel, _travel_bounds
    if kind == "text":
        return _lines, _line_bounds
    raise ValueError(kind)


def direct(payload):
    kind, rows, requests = payload
    exact, _ = _operations(kind)
    costs = tuple(map(exact, rows))
    return tuple(tuple(islice((i for i, x in enumerate(costs) if x <= cap),
                              min(k, len(rows)))) for cap, k in requests)


def _demands(requests):
    needs = {}
    for cap, k in requests:
        if k > needs.get(cap, 0):
            needs[cap] = k
    return needs


def strong(payload):
    """Compile the requested thresholds to cumulative membership masks."""
    kind, rows, requests = payload
    exact, bounds = _operations(kind)
    needs = _demands(requests)
    caps = sorted(needs)
    if not caps:
        return ((),) * len(requests)
    buckets = [0] * (len(caps) + 1)
    for i, row in enumerate(rows):
        low, high = bounds(row)
        j = bisect_left(caps, low)
        if j == len(caps):
            continue
        if caps[j] < high:
            j = bisect_left(caps, exact(row), j)
        buckets[j] |= 1 << i

    answers = {}
    mask = 0
    for cap, group in zip(caps, buckets):
        mask |= group
        remaining, take = mask, needs[cap]
        ids = []
        while remaining and len(ids) < take:
            bit = remaining & -remaining
            ids.append(bit.bit_length() - 1)
            remaining ^= bit
        answers[cap] = tuple(ids)
    return tuple(answers[cap][:k] if k else () for cap, k in requests)


def optimized(payload):
    """Only refine a bound when a still-unfilled subscriber splits it."""
    kind, rows, requests = payload
    exact, bounds = _operations(kind)
    needs = _demands(requests)
    caps = sorted(needs, reverse=True)
    result = {cap: [] for cap in caps}
    # Successors let any finished group leave the ordered scan in O(1).
    end = len(caps)
    successor = list(range(1, end + 1))
    head = 0
    for i, row in enumerate(rows):
        if head == end:
            break
        low, high = bounds(row)
        prev, j = -1, head
        while j < end:
            cap = caps[j]
            if cap < low:
                break
            if cap < high:
                low = high = exact(row)
                if cap < low:
                    break
            ids = result[cap]
            ids.append(i)
            if len(ids) == needs[cap]:
                if prev < 0:
                    head = successor[j]
                else:
                    successor[prev] = successor[j]
            else:
                prev = j
            j = successor[j]
    answers = {cap: tuple(ids) for cap, ids in result.items()}
    return tuple(answers[cap][:k] if k else () for cap, k in requests)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def viewers(caps):
        return tuple((cap, 1 + draw(5)) for _ in range(4) for cap in caps)

    offers = []
    for _ in range(30):
        need = 10 + draw(44)
        unit = 2 + draw(4)
        sizes = (4 + draw(5), 9 + draw(6), 15 + draw(8))
        offers.append((need, tuple((s, s * unit + draw(s)) for s in sizes)))
    orders = viewers((40, 60, 80, 100, 120, 140, 160, 200, 240))

    grids = []
    for _ in range(36):
        h, w = 4 + draw(10), 4 + draw(10)
        grids.append(tuple(tuple(1 if draw(4) else 2 + draw(3)
                                 for _ in range(w)) for _ in range(h)))
    routes = viewers(tuple(range(9, 32, 2)))

    def card(count):
        width = 36 + draw(17)
        words = ("presentation"[:1 + draw(12)] for _ in range(count))
        return width, " ".join(words)

    cards = tuple(card(25 + draw(200)) for _ in range(48))
    displays = viewers(tuple(range(6, 43, 4)))
    compact = tuple(card(5 + draw(12)) for _ in range(48))
    full = tuple((1 + draw(5), 36 + draw(13)) for _ in range(12))
    return {"first": ("packs", tuple(offers), orders),
            "second": ("roads", tuple(grids), routes),
            "third": ("text", cards, displays),
            "adverse": ("text", compact, full)}
