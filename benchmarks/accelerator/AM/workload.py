"""Dispatch previews for short-run jobs in a six-press print farm."""

from random import Random


# Committed seconds, loaded cassette, swap seconds, and sheets per minute
# in the two print modes. All presses accept the same four paper stocks.
_PRESSES = (
    ("A_ready", "A_stock", "A_swap", "A_single", "A_duplex"),
    ("B_ready", "B_stock", "B_swap", "B_single", "B_duplex"),
    ("C_ready", "C_stock", "C_swap", "C_single", "C_duplex"),
    ("D_ready", "D_stock", "D_swap", "D_single", "D_duplex"),
    ("E_ready", "E_stock", "E_swap", "E_single", "E_duplex"),
    ("F_ready", "F_stock", "F_swap", "F_single", "F_duplex"),
)
_SHEETS = (25, 50, 100, 250)
_LATER = 121
_COUNT = 8


def label():
    return "Print farm pickup board"


def k():
    return _COUNT


def score(item, read):
    press, recipe = divmod(item, 32)
    ready, stock, swap, single, duplex = _PRESSES[press]
    seconds = read(ready)
    if read(stock) != recipe // 8:
        seconds += read(swap)
    rate = read(duplex if recipe & 4 else single)
    sheets = _SHEETS[recipe & 3]
    return seconds + (60 * sheets + rate - 1) // rate


def post(value):
    # The board shows whole minutes up to two hours, then a single later bin.
    return -min(_LATER, (value + 59) // 60)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def recipe():
        stock = 0 if pick(3) == 0 else pick(4)
        return 8 * stock + 4 * pick(2) + pick(4)

    def tickets(count):
        # Each order can have multiple identical bundles on the same press.
        runs = []
        while len(runs) < count:
            code = 32 * pick(6) + recipe()
            runs.extend([code] * min(1 + pick(4), count - len(runs)))
        return runs

    fields = []
    for press in _PRESSES:
        settings = (60 + pick(1500), pick(4), 60 + pick(181),
                    45 + pick(46), 22 + pick(24))
        fields.extend(zip(press, settings))
    initial = tuple(fields)
    state = dict(initial)
    queue = tickets(150 + pick(31))
    ordinary = [((), tuple(queue))]
    for poll in range(1, 32):
        updates = []
        if poll % 6:
            ready, stock, swap, single, duplex = _PRESSES[pick(6)]
            event = pick(10)
            if event < 6:
                updates.append((ready, max(0, state[ready] + pick(121) - 75)))
            elif event < 8:
                updates.append((stock, (state[stock] + 1 + pick(3)) % 4))
                updates.append((ready, 90 + pick(900)))
            elif event == 8:
                updates.append((swap, 60 + pick(181)))
            else:
                mode = single if pick(2) else duplex
                updates.append((mode, max(10, state[mode] + pick(9) - 4)))
            state.update(updates)
        action = pick(9)
        if action == 0:
            at = len(queue) if pick(3) else pick(len(queue) + 1)
            queue[at:at] = tickets(3 + pick(7))
        elif action == 1 and len(queue) >= 96:
            del queue[:2 + pick(5)]
        elif action == 2:
            at = 8 + pick(len(queue) - 12)
            block = queue[at:at + 1 + pick(4)]
            del queue[at:at + len(block)]
            queue[:0] = block
        ordinary.append((tuple(updates), tuple(queue)))

    # Compare proposed allocations of the same bulk orders at a shift change.
    # Each plan assigns whole orders to presses and revises the setup sheets.
    orders = [(recipe(), 1 + pick(4)) for _ in range(66)]
    adverse = []
    for _ in range(32):
        changes = []
        for ready, stock, swap, single, duplex in _PRESSES:
            changes.extend(((ready, pick(2400)), (stock, pick(4))))
        pending = orders.copy()
        plan = []
        while pending:
            job, bundles = pending.pop(pick(len(pending)))
            plan.extend([32 * pick(6) + job] * bundles)
        adverse.append((tuple(changes), tuple(plan)))
    return {"ordinary": (initial, tuple(ordinary)), "adverse": (initial, tuple(adverse))}


def _write_press(book, press, fields, durations):
    ready, stock, swap, single, duplex = _PRESSES[press]
    for rate in (fields[single], fields[duplex]):
        if rate not in durations:
            durations[rate] = tuple((60 * q + rate - 1) // rate for q in _SHEETS)
    runs = durations[fields[single]] + durations[fields[duplex]]
    start = fields[ready] + 59
    changed = start + fields[swap]
    present = bytes(min(_LATER, (start + d) // 60) for d in runs)
    other = bytes(min(_LATER, (changed + d) // 60) for d in runs)
    loaded = fields[stock]
    book[32*press:32*press+32] = other * loaded + present + other * (3 - loaded)


def _rank(minutes):
    # Visit bins in time order, then positions left to right within a bin.
    order = []
    for value in sorted(set(minutes)):
        pos = minutes.find(value)
        while pos >= 0:
            order.append(pos)
            if len(order) == _COUNT:
                return tuple(order), value
            pos = minutes.find(value, pos + 1)


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    owner = {name: i for i, group in enumerate(_PRESSES) for name in group}
    dirty = set(range(len(_PRESSES)))
    durations = {}
    book = bytearray(256)
    previous = None
    cutoff = None
    answers = []
    for changes, items in frames:
        for name, replacement in changes:
            if fields[name] != replacement:
                fields[name] = replacement
                dirty.add(owner[name])
        if items != previous:
            codes = bytes(items)
            previous = items
        elif not dirty:
            answers.append(answers[-1])
            continue
        for press in dirty:
            _write_press(book, press, fields, durations)
        dirty.clear()
        minutes = codes.translate(book)

        # Entries worse than the old last winner can be replaced by one
        # sentinel. Even the length of a trailing run of losers is immaterial.
        if cutoff is not None:
            view = minutes.translate(clip).rstrip(b"\xff")
            if view == saved:
                answers.append(answers[-1])
                continue
        winners, limit = _rank(minutes)
        if cutoff != limit:
            cutoff = limit
            clip = bytes(range(limit + 1)) + b"\xff" * (255 - limit)
            view = minutes.translate(clip).rstrip(b"\xff")
        saved = view
        answers.append(winners)
    return tuple(answers)
