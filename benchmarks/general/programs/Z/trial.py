"""Queued point reads from frozen logs with replaceable, independent slots."""

from random import Random


def _paint(tile, patch):
    offset, pixels = patch
    return tile[:offset] + pixels + tile[offset + len(pixels):]


def _admit(state, delta):
    limit, used, declined = state
    after = used + delta
    if after > limit:
        return limit, limit, declined + after - limit
    return limit, max(after, 0), declined


def _recent(menu, command):
    if command in menu:
        i = menu.index(command)
        return (command,) + menu[:i] + menu[i + 1:]
    return (command,) + menu[:5]


def _model(kind):
    if kind == "tile":
        return bytes(64), _paint
    if kind == "garage":
        return (50, 0, 0), _admit
    if kind == "menu":
        return (), _recent
    raise ValueError("unknown application")


def _interval(rows, slot, start, stop, state, step):
    """Start at the most recent replacement or at a known earlier answer."""
    edits = []
    for p in range(stop - 1, start - 1, -1):
        record = rows[p]
        if record[0] == slot:
            if record[1]:
                state = record[2]
                break
            if len(edits) == 64:
                # Replay only the unread part. Keep the in-hand update at p.
                for j in range(start, p):
                    k, reset, arg = rows[j]
                    if k == slot:
                        state = arg if reset else step(state, arg)
                state = step(state, record[2])
                break
            edits.append(record[2])
    for arg in reversed(edits):
        state = step(state, arg)
    return state


def direct(payload):
    kind, rows, reads = payload
    initial, step = _model(kind)
    return tuple(_interval(rows, key, 0, cut, initial, step) for cut, key in reads)


def strong(payload):
    """Sort per slot. No record is inspected twice for the same slot."""
    kind, rows, reads = payload
    initial, step = _model(kind)
    groups = {}
    for i, (cut, key) in enumerate(reads):
        groups.setdefault(key, []).append((cut, i))
    out = [None] * len(reads)
    for key, cuts in groups.items():
        cuts.sort()
        prev, state = 0, initial
        for cut, i in cuts:
            if cut != prev:
                state = _interval(rows, key, prev, cut, state, step)
                prev = cut
            out[i] = state
    return tuple(out)


def _sweep(rows, reads, order, initial, step):
    """One forward pass over the relevant prefix for dense, long histories."""
    active = {}
    for i in order:
        active[reads[i][1]] = [initial, i]
    out = [None] * len(reads)
    start = 0
    for i in order:
        cut, key = reads[i]
        for p in range(start, cut):
            slot, reset, arg = rows[p]
            cell = active.get(slot)
            if cell is not None:
                cell[0] = arg if reset else step(cell[0], arg)
        start = cut
        out[i], last = active[key]
        if i == last:
            del active[key]
    return tuple(out)


def _emit(stack, state, step, out):
    # Ordinals are ints, log records are tuples. No state needs a sentinel.
    for item in reversed(stack):
        if type(item) is int:
            out[item] = state
        else:
            state = step(state, item[2])


def optimized(payload):
    """Scan overlapping intervals together, jumping over undemanded history."""
    kind, rows, reads = payload
    if len(reads) < 2:
        return direct(payload)
    first = reads[0][1]
    if all(slot == first for _, slot in reads):
        return strong(payload)

    initial, step = _model(kind)
    order = sorted(range(len(reads)), key=lambda i: reads[i][0])
    out = [None] * len(reads)
    pending = {}
    room = 2 * len(reads) + 64
    pos = 0
    # A final walk to cut zero resolves demands without an assignment.
    for j in range(len(order) - 1, -2, -1):
        if j >= 0:
            i = order[j]
            cut, key = reads[i]
        else:
            cut = 0
        if pending:
            for p in range(pos - 1, cut - 1, -1):
                record = rows[p]
                slot = record[0]
                stack = pending.get(slot)
                if stack is None:
                    continue
                if record[1]:
                    _emit(stack, record[2], step, out)
                    room += len(stack)
                    del pending[slot]
                    if not pending:
                        break
                else:
                    if not room:
                        return _sweep(rows, reads, order, initial, step)
                    stack.append(record)
                    room -= 1
        if j >= 0:
            if not room:
                return _sweep(rows, reads, order, initial, step)
            pending.setdefault(key, []).append(i)
            room -= 1
            pos = cut
    for stack in pending.values():
        _emit(stack, initial, step, out)
    return tuple(out)


def label():
    return (
        "Reconstruct visible paint tiles at selected undo positions",
        "Audit occupancy and refused arrivals at several parking garages",
        "Recover recent-command menus before desktop workspace switches",
        "Read crowded command histories without workspace switches",
    )


def _shuffle(items, draw):
    for i in range(len(items) - 1, 0, -1):
        j = draw(i + 1)
        items[i], items[j] = items[j], items[i]
    return tuple(items)


def _tiles(draw):
    rows, reads = [], []
    for page in range(32):
        start = len(rows)
        # Load a visible rectangle in a new page. Background drawing continues
        # on other tile slots throughout the journal.
        for k in _shuffle(list(range(16)), draw):
            rows.append((k, True, bytes([draw(256)]) * 64))
        for block in range(2):
            targets = list(range(16)) + [16 + draw(8192) for _ in range(72)]
            for k in _shuffle(targets, draw):
                width = 1 + draw(8)
                offset = draw(8) * 8 + draw(9 - width)
                rows.append((k, False, (offset, bytes([draw(256)]) * width)))
        if page in (11, 30):
            for cut in (start + 90 + draw(15), start + 174 + draw(19)):
                reads.extend((cut, k) for k in range(16))
    return "tile", tuple(rows), _shuffle(reads, draw)


def _garages(draw):
    rows, reads = [], []
    for shift in range(24):
        start = len(rows)
        for k in _shuffle(list(range(20)), draw):
            capacity = 30 + draw(100)
            rows.append((k, True, (capacity, draw(capacity + 1), 0)))
        # Each local shift report also contains traffic from other districts.
        for hour in range(4):
            targets = list(range(20)) + [20 + draw(900) for _ in range(38)]
            for k in _shuffle(targets, draw):
                rows.append((k, False, draw(41) - 18))
        if shift == 22:
            for k in range(20):
                for hour in (1, 2, 3):
                    reads.append((start + 20 + 58 * hour + draw(59), k))
    return "garage", tuple(rows), _shuffle(reads, draw)


def _menus(draw):
    rows, reads = [], []
    for session in range(40):
        start = len(rows)
        for k in _shuffle(list(range(12)), draw):
            rows.append((k, True, (draw(64),)))
        for _ in range(132):
            k = draw(12) if draw(3) else 12 + draw(2500)
            rows.append((k, False, draw(64)))
        if session in (8, 21, 38):
            for k in range(12):
                reads.extend(((start + 48 + draw(32), k), (start + 120 + draw(25), k)))
    return "menu", tuple(rows), _shuffle(reads, draw)


def _dense(draw):
    rows = tuple((draw(2), False, draw(32)) for _ in range(192))
    reads = [(t + draw(9), k) for t in range(8, 192, 16) for k in range(2)]
    return "menu", rows, _shuffle(reads, draw)


def cases(seed):
    rand = Random(seed)

    def draw(n):
        return int(n * rand.random())

    return {
        "first": _tiles(draw),
        "second": _garages(draw),
        "third": _menus(draw),
        "adverse": _dense(draw),
    }
