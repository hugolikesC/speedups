"""Incremental evaluation of ordered views over an editable table."""

from random import Random


def _basket(table, lines):
    total = 0
    for item, count in lines:
        price, promotion = table[item]
        minimum, percent = table[promotion]
        subtotal = price * count
        total += subtotal - (subtotal * percent // 100 if count >= minimum else 0)
    return total


def _keypad(table, keys):
    state = 0
    for key in keys:
        state = table[4 * state + key]
    return state


def _height(table, point):
    width = table[0]
    x, y = point
    i = 1 + (y >> 2) * width + (x >> 2)
    dx, dy = x & 3, y & 3
    top = (4 - dx) * table[i] + dx * table[i + 1]
    bottom = (4 - dx) * table[i + width] + dx * table[i + width + 1]
    return ((4 - dy) * top + dy * bottom + 8) // 16


def _operation(name):
    if name == 'basket':
        return _basket
    if name == 'keypad':
        return _keypad
    if name == 'height':
        return _height
    raise ValueError(name)


def _rebuild(evaluate, table, views, edits, history):
    snapshot = tuple([evaluate(table, view) for view in views])
    history.append(snapshot)
    for slot, value in edits:
        if table[slot] != value:
            table[slot] = value
            snapshot = tuple([evaluate(table, view) for view in views])
        history.append(snapshot)
    return tuple(history)


def direct(payload):
    name, initial, views, edits = payload
    return _rebuild(_operation(name), list(initial), views, edits, [])


class _Reads:
    __slots__ = ('table', 'used')

    def __init__(self, table):
        self.table = table

    def __getitem__(self, slot):
        self.used.add(slot)
        return self.table[slot]


def _forward(evaluate, table, views, edits):
    reads = _Reads(table)
    footprints = []
    answers = []
    for view in views:
        reads.used = set()
        answers.append(evaluate(reads, view))
        footprints.append(reads.used)

    snapshot = tuple(answers)
    history = [snapshot]
    broad = False
    changes = iter(edits)
    for slot, value in changes:
        if table[slot] != value:
            table[slot] = value
            dirty = [j for j, used in enumerate(footprints) if slot in used]
            dense = 2 * len(dirty) > len(views)
            if dense and broad:
                return _rebuild(evaluate, table, views, changes, history)
            broad = dense
            if dirty:
                for j in dirty:
                    reads.used = footprints[j]
                    reads.used.clear()
                    answers[j] = evaluate(reads, views[j])
                snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def strong(payload):
    name, initial, views, edits = payload
    return _forward(_operation(name), list(initial), views, edits)


class _Readers:
    __slots__ = ('table', 'users', 'bit')

    def __init__(self, table):
        self.table = table
        self.users = [0] * len(table)

    def __getitem__(self, slot):
        self.users[slot] |= self.bit
        return self.table[slot]


def _reverse(evaluate, table, views, edits):
    reads = _Readers(table)
    users = reads.users
    answers = []
    for j, view in enumerate(views):
        reads.bit = 1 << j
        answers.append(evaluate(reads, view))

    snapshot = tuple(answers)
    history = [snapshot]
    broad = False
    changes = iter(edits)
    for slot, value in changes:
        if table[slot] != value:
            table[slot] = value
            dirty = users[slot]
            dense = 2 * dirty.bit_count() > len(views)
            if dense and broad:
                return _rebuild(evaluate, table, views, changes, history)
            broad = dense
            if dirty:
                # Retire this bucket only. Evaluations register fresh reads.
                # Stale bits in other buckets can only cause extra evaluations.
                users[slot] = 0
                while dirty:
                    j = dirty.bit_length() - 1
                    reads.bit = 1 << j
                    dirty ^= reads.bit
                    answers[j] = evaluate(reads, views[j])
                snapshot = tuple(answers)
        history.append(snapshot)
    return tuple(history)


def optimized(payload):
    name, initial, views, edits = payload
    return _reverse(_operation(name), list(initial), views, edits)


def label():
    return ('Update basket totals as prices and promotions change',
            'Replay saved keypad sequences after transition edits',
            'Refresh interpolated heights at fixed survey points',
            'Reprice all baskets after each storewide discount change')


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def baskets(shared):
        def record(slot):
            if slot < 64:
                return (1 if shared else 1 + pick(4), 1 + pick(40))
            return (50 + pick(5000), 0 if shared else pick(64))

        products = tuple(record(i) for i in range(512))
        views = tuple(tuple((64 + pick(448), 1 + pick(6)) for _ in range(2))
                      for _ in range(64))
        edits = []
        for _ in range(120):
            slot = 0 if shared else pick(512)
            edits.append((slot, record(slot)))
        return 'basket', products, views, tuple(edits)

    first = baskets(False)
    transitions = tuple(pick(64) for _ in range(256))
    sequences = tuple(bytes(pick(4) for _ in range(4 + pick(4))) for _ in range(64))
    updates = tuple((pick(256), pick(64)) for _ in range(120))
    second = 'keypad', transitions, sequences, updates
    grid = (24,) + tuple(pick(2000) for _ in range(24 * 24))
    points = tuple((pick(92), pick(92)) for _ in range(64))
    edits = tuple((1 + pick(576), pick(2000)) for _ in range(120))
    third = 'height', grid, points, edits
    return {'first': first, 'second': second, 'third': third, 'adverse': baskets(True)}
