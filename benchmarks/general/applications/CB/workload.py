"""Shelf counts and missing units by replenishment priority."""

from random import Random


def _status(target, on_hand):
    if on_hand == 0:
        priority = 3
    elif 4 * on_hand <= target:
        priority = 2
    elif 2 * on_hand <= target:
        priority = 1
    else:
        priority = 0
    return (priority << 6) | (target - on_hand)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    size = 3600 + pick(601)
    targets = []
    stock = []
    popular = []
    export = bytearray()
    sku = 1_000_000 + pick(100_000)
    for i in range(size):
        sku += 1 + pick(120)
        target = 8 + pick(56)
        quantity = max(pick(target + 1), pick(target + 1))
        targets.append(target)
        stock.append(quantity)
        if pick(5) == 0:
            popular.append(i)
        export.extend(sku.to_bytes(3, "big"))
        export.append(_status(target, quantity))

    snapshots = [bytes(export)]
    for _ in range(24):
        # Each five-minute interval has sales and a limited shelf refill round.
        for _ in range(100 + pick(81)):
            i = popular[pick(len(popular))] if popular and pick(2) else pick(size)
            sold = 2 if pick(6) == 0 else 1
            stock[i] = max(0, stock[i] - sold)
            export[4 * i + 3] = _status(targets[i], stock[i])
        for _ in range(10):
            for _ in range(12):
                i = pick(size)
                if 4 * stock[i] <= targets[i]:
                    stock[i] = targets[i]
                    export[4 * i + 3] = _status(targets[i], stock[i])
                    break
        snapshots.append(bytes(export))
    return {"Retail shelf shortfalls by replenishment priority": tuple(snapshots)}


def _filters():
    codes = bytes(range(256))
    return tuple((base, codes[:base] + codes[base + 64:])
                 for base in (0, 64, 128, 192))


def _totals(column, filters):
    result = []
    for base, discard in filters:
        group = column.translate(None, discard)
        n = len(group)
        result.append((n, sum(group) - base * n))
    return tuple(result)


def scan(data):
    """Return the length modulo four and the views for all incoming alignments."""
    filters = _filters()
    return len(data) % 4, tuple(_totals(data[i::4], filters) for i in (3, 2, 1, 0))


def merge(a, b):
    shift, left = a
    remainder, right = b
    views = []
    for phase, totals in enumerate(left):
        following = right[(phase + shift) % 4]
        views.append(tuple((n + m, missing + extra)
                           for (n, missing), (m, extra) in zip(totals, following)))
    return (shift + remainder) % 4, tuple(views)


class _ShelfReport:
    def __init__(self):
        self.filters = _filters()
        self.columns = (None,) * 4
        self.views = ()

    def apply(self, data):
        # Compare the actual columns, including any reordered identifiers.
        columns = (data[3::4], data[2::4], data[1::4], data[::4])
        views = tuple(self.views[i] if column == self.columns[i]
                      else _totals(column, self.filters)
                      for i, column in enumerate(columns))
        self.columns = columns
        self.views = views
        return len(data) % 4, views


def special():
    return _ShelfReport()
