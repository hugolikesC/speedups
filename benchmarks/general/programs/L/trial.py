"""Piecewise-constant group reports controlled by a single integer."""

from bisect import bisect_right
from itertools import accumulate, islice
from random import Random


def label():
    return (
        "Scheduled power by zone while scrubbing a timeline",
        "Column heights while resizing stacks of text cards",
        "Supplier cost per kit at different order quantities",
        "Depot costs for topping up shelves in whole cartons",
    )


def cases(seed):
    rng = Random(seed)

    def pick(size):
        return rng.getrandbits(32) % size

    loads = []
    for i in range(96):
        start = pick(40000)
        loads.append((i % 24, start, start + 300 + pick(6900), 20 + pick(1800)))
    # Four stretches of playback with seeks.
    times = []
    for _ in range(4):
        start = pick(30000)
        times.extend(start + j * 240 + pick(30) for j in range(48))

    cards = tuple((i % 16, 75 + pick(1210), 8 + pick(33), 2 + pick(4),
                   12 + pick(12), 24 + pick(40)) for i in range(64))
    widths = tuple(110 + 4 * (j if j < 96 else 191 - j) + pick(4) for j in range(160))

    components = []
    for i in range(80):
        pieces = 1 + pick(6)
        cost = 40 + pick(1200)
        first = 20 + pick(1200)
        second = first + 20 + pick(2400)
        components.append((i % 20, pieces, cost, first, cost * 9 // 10,
                           second, cost * 4 // 5))
    orders = tuple(1 + pick(1600) for _ in range(224))

    stock = []
    for i in range(96):
        on_hand, pack = pick(630), 4 + pick(25)
        limit = on_hand + (4 + pick(7)) * pack - pick(pack)
        stock.append((i % 6, on_hand, limit, pack, 200 + pick(3500)))
    targets = tuple(100 + pick(720) for _ in range(32))

    return {
        "first": ("load", 24, tuple(loads), tuple(times)),
        "second": ("cards", 16, cards, widths),
        "third": ("kits", 20, tuple(components), orders),
        "adverse": ("restock", 6, tuple(stock), targets),
    }


def _scan(kind, groups, rows, x):
    totals = [0] * groups
    if kind == "load":
        for g, start, end, watts in rows:
            if start <= x < end:
                totals[g] += watts
    elif kind == "cards":
        for g, advance, inset, cap, pitch, frame in rows:
            space = x - inset
            lines = cap if space <= 0 else min(cap, (advance + space - 1) // space)
            totals[g] += frame + lines * pitch
    elif kind == "kits":
        for g, count, price, low, bulk, high, volume in rows:
            quantity = x * count
            unit = volume if quantity >= high else bulk if quantity >= low else price
            totals[g] += count * unit
    elif kind == "restock":
        for g, stock, limit, pack, cost in rows:
            needed = min(x, limit) - stock
            if needed > 0:
                totals[g] += ((needed + pack - 1) // pack) * cost
    else:
        raise ValueError(kind)
    return tuple(totals)


def direct(payload):
    kind, groups, rows, points = payload
    return tuple(_scan(kind, groups, rows, x) for x in points)


def _steps(kind, rows, base):
    """Add initial contributions to base and yield (first x, group, delta)."""
    if kind == "load":
        for g, start, end, watts in rows:
            yield start, g, watts
            yield end, g, -watts
    elif kind == "cards":
        for g, advance, inset, cap, pitch, frame in rows:
            base[g] += frame + cap * pitch
            for k in range(1, cap):
                yield inset + (advance + k - 1) // k, g, -pitch
    elif kind == "kits":
        for g, count, price, low, bulk, high, volume in rows:
            base[g] += count * price
            yield (low + count - 1) // count, g, count * (bulk - price)
            yield (high + count - 1) // count, g, count * (volume - bulk)
    elif kind == "restock":
        for g, stock, limit, pack, cost in rows:
            for x in range(stock + 1, limit + 1, pack):
                yield x, g, cost
    else:
        raise ValueError(kind)


def _prepare(payload):
    kind, groups, rows, points = payload
    if len(points) < 4:
        return None
    # Count only the announced batch size. Never look ahead at a position.
    budget = min(8192, len(rows) * len(points) // 4)
    base = [0] * groups
    steps = list(islice(_steps(kind, rows, base), budget + 1))
    if len(steps) > budget:
        return None
    return base, steps


def _columns(base, steps, points):
    """Independent per-group prefix sums and exact query memoization."""
    buckets = [[] for _ in base]
    for cut, g, delta in steps:
        buckets[g].append((cut, delta))

    index = []
    for start, bucket in zip(base, buckets):
        if bucket:
            bucket.sort()
            cuts, changes = zip(*bucket)
            totals = tuple(accumulate(changes, initial=start))
            index.append((cuts, totals))
        else:
            index.append(((), (start,)))

    seen = {}
    out = []
    for x in points:
        answer = seen.get(x)
        if answer is None:
            answer = tuple([totals[bisect_right(cuts, x)] for cuts, totals in index])
            seen[x] = answer
        out.append(answer)
    return tuple(out)


def strong(payload):
    program = _prepare(payload)
    if program is None:
        return direct(payload)
    return _columns(*program, payload[3])


def _joint(groups, steps, positions):
    # Stop if even the possible column lookups are fewer than the changes.
    return steps <= groups * positions and (steps + 1) * groups <= 32768


def optimized(payload):
    program = _prepare(payload)
    if program is None:
        return direct(payload)
    base, steps = program
    points = payload[3]
    if not _joint(len(base), len(steps), len(points)):
        return _columns(base, steps, points)

    # A snapshot immediately before each distinct cut and one after the last.
    # No intermediate value at a tied cut can escape into the answers.
    steps.sort()
    cuts, snapshots = [], []
    previous = None
    for cut, g, delta in steps:
        if cut != previous:
            cuts.append(cut)
            snapshots.append(tuple(base))
            previous = cut
        base[g] += delta
    snapshots.append(tuple(base))
    return tuple(snapshots[bisect_right(cuts, x)] for x in points)
