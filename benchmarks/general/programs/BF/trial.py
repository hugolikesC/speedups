"""Exact run totals for repeated, ordered batches of actions."""

from random import Random


_LIMIT = 128
_SMALL = 6


def label():
    return (
        "Seal cartons while packing repeated product kits",
        "Count wall contacts during repeated robot patrols",
        "Count reroutes in rotating worker assignments",
        "Pack short production lots into high-capacity bins",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def lots(count, low, span):
        return tuple((low + pick(span), bytes(2 + pick(10) for _ in range(4 + pick(4))))
                     for _ in range(count))

    kits = ("pack", 160 + pick(50), pick(30), lots(6, 430, 210))
    side = 8 + pick(6)
    patrols = []
    for _ in range(5):
        turn, back = (b"L", b"R") if pick(2) else (b"R", b"L")
        word = b"F" * (2 + pick(4)) + turn + b"F" * (1 + pick(3)) + back
        patrols.append((260 + pick(160), word))
    robot = ("patrol", side, (pick(side), pick(side), 1, 0), tuple(patrols))

    # Each mask names workers qualified for one job in a repeating order.
    workers = 16
    batches = []
    for _ in range(7):
        masks = []
        for _ in range(3 + pick(3)):
            mask = (1 << workers) - 1
            for _ in range(2 + pick(3)):
                mask &= ~(1 << pick(workers))
            masks.append(mask)
        batches.append((470 + pick(220), tuple(masks)))
    routing = ("route", workers, pick(workers), tuple(batches))
    bulk = ("pack", 9000 + pick(500), pick(500), lots(16, 70, 40))
    return {"first": kits, "second": robot, "third": routing, "adverse": bulk}


def _pack(capacity, used, items):
    seals = 0
    for item in items:
        if used + item > capacity:
            seals += 1
            used = item
        else:
            used += item
    return used, seals


def _patrol(side, pose, commands):
    x, y, dx, dy = pose
    hits = 0
    for command in commands:
        if command == 76:  # L
            dx, dy = -dy, dx
        elif command == 82:  # R
            dx, dy = dy, -dx
        else:  # F
            if not (0 <= x + dx < side and 0 <= y + dy < side):
                dx, dy = -dx, -dy
                hits += 1
            x += dx
            y += dy
    return (x, y, dx, dy), hits


def _route(workers, cursor, masks):
    reroutes = 0
    for mask in masks:
        if not mask & (1 << cursor):
            eligible = (mask & (-1 << cursor)) or mask
            cursor = (eligible & -eligible).bit_length() - 1
            reroutes += 1
        cursor += 1
        if cursor == workers:
            cursor = 0
    return cursor, reroutes


def _scan(kind):
    if kind == "pack":
        return _pack
    if kind == "patrol":
        return _patrol
    if kind == "route":
        return _route
    raise ValueError("unknown operation")


def direct(payload):
    kind, config, state, batches = payload
    scan = _scan(kind)
    total, answers = 0, []
    for copies, word in batches:
        state, increment = scan(config, state, word * copies)
        total += increment
        answers.append((state, total))
    return tuple(answers)


def _tabulate(scan, config, state, total, copies, word):
    # After a repeated entry every reachable transition is in the table.
    table = {}
    budget = min(copies // 2, _LIMIT)
    for i in range(budget):
        if state in table:
            a, x = table[state]
            b, y = table[a]
            if b == state:  # Includes both fixed points and alternating states.
                pairs, extra = divmod(copies - i, 2)
                total += pairs * (x + y)
                return (a, total + x) if extra else (state, total)
            for _ in range(i, copies):
                state, inc = table[state]
                total += inc
            return state, total
        table[state] = result = scan(config, state, word)
        state, inc = result
        total += inc
    state, inc = scan(config, state, word * (copies - budget))
    return state, total + inc


def _jump(scan, config, state, total, copies, word):
    # Prefix j records the state and total *before* copy j.
    seen, prefix = {}, []
    budget = min(copies // 2, _LIMIT)
    for i in range(budget):
        start = seen.get(state)
        if start is not None:
            cycles, tail = divmod(copies - start, i - start)
            end, subtotal = prefix[start + tail]
            return end, subtotal + cycles * (total - prefix[start][1])
        seen[state] = i
        prefix.append((state, total))
        state, inc = scan(config, state, word)
        total += inc
    state, inc = scan(config, state, word * (copies - budget))
    return state, total + inc


def _run(payload, repeat):
    kind, config, state, batches = payload
    scan = _scan(kind)
    answers, total = [], 0
    for copies, word in batches:
        if copies < _SMALL:
            state, inc = scan(config, state, word * copies)
            total += inc
        else:
            state, total = repeat(scan, config, state, total, copies, word)
        answers.append((state, total))
    return tuple(answers)


def strong(payload):
    return _run(payload, _tabulate)


def optimized(payload):
    return _run(payload, _jump)
