"""Pickup availability for independent requests on a shared equipment board."""

from random import Random


def label():
    return "Office equipment pickup slots"


def score(item, read):
    """Minutes until the entire request can be collected, or -1 if unknown."""
    pool, offset = divmod(item, 8)
    delay = read(f"desk_{pool // 4}")
    if delay < 0:
        return -1
    ready = read(f"free_{pool}")
    if ready > offset:
        return delay
    if ready + read(f"back_{pool}") <= offset:
        return -1
    return max(delay, read(f"wait_{pool}"))


def post(value):
    """Slot 1 is now. Slots 2 through 9 are the next eight quarter hours."""
    if value < 0 or value > 120:
        return 0
    return 1 + (value + 14) // 15


def special(payload):
    """Compile each pool's quantity bands into a one-byte lookup per request."""
    initial, frames = payload
    desks = [0] * 8
    free = [0] * 32
    back = [0] * 32
    wait = [0] * 32
    columns = {"desk": desks, "free": free, "back": back, "wait": wait}
    routes = {}
    dirty = 0
    for name, value in initial:
        kind, number = name.split("_")
        i = int(number)
        column = columns[kind]
        minutes = kind in ("desk", "wait")
        column[i] = post(value) if minutes else min(8, value)
        mask = 15 << (4 * i) if kind == "desk" else 1 << i
        routes[name] = column, i, minutes, mask
        dirty |= mask

    # Every table and routing structure belongs to this one stream.
    runs = tuple(bytes([code]) * 8 for code in range(10))
    table = bytearray(256)
    previous_items = previous_values = None
    answers = []
    for changes, items in frames:
        for name, value in changes:
            column, i, minutes, mask = routes[name]
            new = post(value) if minutes else min(8, value)
            if column[i] != new:
                column[i] = new
                dirty |= mask

        redraw = bool(dirty)
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            pool = bit.bit_length() - 1
            opening = desks[pool // 4]
            if not opening:
                row = runs[0]
            else:
                now = free[pool]
                total = min(8, now + back[pool])
                due = wait[pool]
                later = max(opening, due) if due else 0
                row = runs[opening][:now] + runs[later][:total - now] + runs[0][total:]
            start = 8 * pool
            table[start:start + 8] = row

        if items != previous_items:
            keys = bytes(items)
            previous_items = items
            redraw = True
        if redraw:
            # Translate preserves order and multiplicity even on a new page.
            values = keys.translate(table)
            if values != previous_values:
                reply = tuple(values)
                previous_values = values
        answers.append(reply)
    return tuple(answers)


def _inventory(rng, fields, pool):
    ready = rng.randrange(10)
    fields[f"free_{pool}"] = ready
    fields[f"back_{pool}"] = rng.randrange(13 - ready)
    fields[f"wait_{pool}"] = rng.randint(5, 155)


def _requests(rng, count, bulk):
    rows = []
    for _ in range(count):
        pool = rng.randrange(32)
        quantity = rng.randint(1, 8) if bulk else rng.choice((1, 1, 1, 2, 2, 3, 4, 6, 8))
        rows.append(8 * pool + quantity - 1)
    return rows


def _minor_update(rng, current, edits, pool):
    ready, coming, eta = f"free_{pool}", f"back_{pool}", f"wait_{pool}"
    action = rng.randrange(3)
    if action == 0 and current[coming]:
        # A revised return estimate can move within the same pickup slot.
        edits[eta] = max(0, current[eta] + rng.choice((-13, -4, 3, 8, 17)))
    elif action == 1 and current[coming]:
        count = rng.randint(1, current[coming])
        edits[ready] = current[ready] + count
        edits[coming] = current[coming] - count
    elif current[ready]:
        edits[ready] = current[ready] - rng.randint(1, min(3, current[ready]))
    else:
        _inventory(rng, edits, pool)


def _stream(rng, turnover):
    state = {}
    for desk in range(8):
        state[f"desk_{desk}"] = rng.choice((0, 0, 0, 0, 5, 20, -1))
        for pool in range(4 * desk, 4 * desk + 4):
            _inventory(rng, state, pool)
    initial = tuple(state.items())
    rows = _requests(rng, rng.randint(154, 190), turnover)
    frames = []
    for step in range(32):
        edits = {}
        if turnover and step:
            # Each event session brings new groups and a fresh inventory sweep.
            for pool in rng.sample(range(32), rng.randint(14, 24)):
                _inventory(rng, edits, pool)
            for desk in rng.sample(range(8), 3):
                edits[f"desk_{desk}"] = rng.choice((-1, 0, 0, 10, 20, 35, 60))
            rows = _requests(rng, rng.randint(144, 206), True)
        elif step:
            for pool in rng.sample(range(32), rng.choice((0, 1, 1, 2, 2, 3))):
                _minor_update(rng, state, edits, pool)
            if step % 6 == 0:
                name = f"desk_{rng.randrange(8)}"
                edits[name] = 0 if state[name] else rng.choice((-1, 15, 25))
            # Most refreshes keep the same queue. Occasionally insert a
            # group, rotate to the next page, remove jobs or change priority.
            event = step % 16
            if event == 4:
                i = rng.randrange(len(rows) + 1)
                rows[i:i] = _requests(rng, rng.randint(5, 12), False)
            elif event == 8:
                i = rng.randint(10, 24)
                rows = rows[i:] + rows[:i]
            elif event == 12:
                i = rng.randrange(len(rows) - 12)
                del rows[i:i + rng.randint(5, 12)]
            elif event == 0:
                rng.shuffle(rows)

        changes = tuple((name, v) for name, v in edits.items() if state[name] != v)
        state.update(changes)
        frames.append((changes, tuple(rows)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
