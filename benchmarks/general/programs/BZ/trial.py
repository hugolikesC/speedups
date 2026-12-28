"""Maintain an ordered view of many pure queries after each edit batch."""

from random import Random


def label():
    return (
        "Line totals during edits to a sales order",
        "Grayscale layer preview during short brush strokes",
        "Next three stops on every shuttle sign after route diversions",
        "Order-wide repricing across all discount bands",
    )


def _price(s, i, n):
    units = s[i]
    if not units:
        return 0
    band = s[2*n+i]
    return (units * s[n+i] * (10000 - s[3*n+band]) + 5000) // 10000


def _pixel(s, i, n):
    alpha = s[i]
    if alpha == 0:
        return s[2*n+i]
    if alpha == 255:
        return s[n+i]
    return (alpha*s[n+i] + (255-alpha)*s[2*n+i] + 127) // 255


def _sign(s, i, n):
    first = s[i]
    second = s[first]
    return first, second, s[second]


def _query(tag):
    if tag == "order":
        return _price
    if tag == "layers":
        return _pixel
    if tag == "shuttle":
        return _sign
    raise ValueError(tag)


def _full(query, cells, n):
    return tuple([query(cells, i, n) for i in range(n)])


def _finish(frames, query, cells, n, remaining):
    frames.append(_full(query, cells, n))
    for batch in remaining:
        for k, value in batch:
            cells[k] = value
        frames.append(_full(query, cells, n))
    return tuple(frames)


def direct(payload):
    tag, n, initial, batches = payload
    return _finish([], _query(tag), list(initial), n, batches)


class _Trace:
    __slots__ = ("cells", "seen")

    def __init__(self, cells):
        self.cells = cells

    def __getitem__(self, i):
        self.seen.add(i)
        return self.cells[i]


def strong(payload):
    """Exact current read sets, tested against changed keys in each batch."""
    tag, n, initial, batches = payload
    return _by_query(_query(tag), n, initial, batches)


def _by_query(query, n, initial, batches):
    cells = list(initial)
    trace = _Trace(cells)
    deps = [set() for _ in range(n)]
    answers = [None]*n
    for i in range(n):
        trace.seen = deps[i]
        answers[i] = query(trace, i, n)
    frames = [tuple(answers)]
    remaining = iter(batches)
    for batch in remaining:
        changed = set()
        for k, value in batch:
            if cells[k] != value:
                changed.add(k)
                cells[k] = value
        if changed:
            if len(changed) == 1:
                key = changed.pop()
                todo = [i for i, keys in enumerate(deps) if key in keys]
            else:
                disjoint = changed.isdisjoint
                todo = [i for i, keys in enumerate(deps) if not disjoint(keys)]
            if len(todo) == n:
                return _finish(frames, query, cells, n, remaining)
            for i in todo:
                trace.seen = deps[i]
                trace.seen.clear()
                answers[i] = query(trace, i, n)
        frames.append(tuple(answers))
    return tuple(frames)


class _Index:
    __slots__ = ("cells", "masks", "bit")

    def __init__(self, cells):
        self.cells = cells
        self.masks = [0]*len(cells)

    def __getitem__(self, i):
        self.masks[i] |= self.bit
        return self.cells[i]


def optimized(payload):
    """Transpose read sets into conservative, per-cell subscriber masks."""
    tag, n, initial, batches = payload
    return _by_cell(_query(tag), n, initial, batches)


def _by_cell(query, n, initial, batches):
    cells = list(initial)
    index = _Index(cells)
    masks = index.masks
    answers = [None]*n
    for i in range(n):
        index.bit = 1 << i
        answers[i] = query(index, i, n)
    frames = [tuple(answers)]
    full = (1 << n) - 1
    remaining = iter(batches)
    for batch in remaining:
        dirty = 0
        for k, value in batch:
            if cells[k] != value:
                dirty |= masks[k]
                # Every subscriber is scheduled. Only those reading k again
                # will renew, so an abandoned subscription fires at most once.
                masks[k] = 0
                cells[k] = value
        if dirty == full:
            return _finish(frames, query, cells, n, remaining)
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            i = bit.bit_length()-1
            index.bit = bit
            answers[i] = query(index, i, n)
        frames.append(tuple(answers))
    return tuple(frames)


def cases(seed):
    unit = Random(seed).random

    def pick(n):
        return int(unit()*n)

    def values(n, limit, start=0):
        return tuple(start+pick(limit) for _ in range(n))

    def order(n, bulk):
        qty = values(n, 12, int(bulk))
        initial = qty + values(n, 20000, 1) + values(n, 8) + values(8, 3001)
        batches = []
        for t in range(48 if bulk else 80):
            if bulk:
                batch = tuple((3*n+j, pick(3001)) for j in range(8))
            elif t % 29 == 9:
                batch = ((3*n+pick(8), pick(3001)),)
            else:
                column = pick(3)
                value = (pick(12), 1+pick(20000), pick(8))[column]
                batch = ((column*n+pick(n), value),)
            batches.append(batch)
        return "order", n, initial, tuple(batches)

    def layers():
        n = 16*12
        alpha = tuple((0, 255, pick(256))[pick(3)] for _ in range(n))
        initial = alpha + values(2*n, 256)
        strokes = []
        for _ in range(80):
            width = 1+pick(4)
            pos = pick(3)*n + pick(12)*16 + pick(17-width)
            ink = pick(256)
            strokes.append(tuple((pos+j, ink) for j in range(width)))
        return "layers", n, initial, tuple(strokes)

    def shuttle():
        n = 160
        stops = list(range(n))
        for i in range(n-1, 0, -1):
            j = pick(i+1)
            stops[i], stops[j] = stops[j], stops[i]
        initial = tuple(stops)
        changes = []
        for _ in range(72):
            i = pick(n)
            j = (i+1+pick(n-1)) % n
            stops[i], stops[j] = stops[j], stops[i]
            changes.append(((i, stops[i]), (j, stops[j])))
        return "shuttle", n, initial, tuple(changes)

    return {"first": order(144, False), "second": layers(),
            "third": shuttle(), "adverse": order(144, True)}
