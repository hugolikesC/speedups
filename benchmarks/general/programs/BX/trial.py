"""Incremental first matches with a lazily discovered prefix."""

from random import Random


def label():
    return (
        "Choose the first carrier with capacity at an acceptable price",
        "Locate the first calendar conflict including room changeover",
        "Find the first three-day production batch over its quota",
        "Replan a short production run with frequent changes near the start",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def quote():
        return pick(20), 10 + pick(30)

    def booking(i, spread):
        start = 30 * i + pick(4)
        return start, start + 12 + pick(spread)

    n = 1536
    offers = tuple(quote() for _ in range(n))
    revisions = []
    # Interleave temporary discounts at preferred carriers with fleet updates.
    for _ in range(16):
        pos = pick(40)
        revisions.append((pos, (16 + pick(5), 10 + pick(6))))
        for _ in range(8):
            revisions.append((pick(n), quote()))
        revisions.append((pos, quote()))

    rooms = tuple(booking(i, 24 if i < 48 else 17) for i in range(1152))
    moves = []
    # Shorten early sessions in order, interleaving changes to later blocks.
    for block in range(36):
        if block % 3 == 2:
            start, spread = 4 * (block // 3), 14
        else:
            start, spread = 48 + pick(len(rooms) - 51), 19
        for j in range(start, start + 4):
            moves.append((j, booking(j, spread)))

    loads = tuple(pick(8) for _ in range(1024))
    changes = []
    # Two overlapping rush orders expire in reverse order.
    for _ in range(12):
        later, sooner = 24 + pick(24), pick(24)
        changes.append((later, 12 + pick(4)))
        changes.append((sooner, 12 + pick(4)))
        for _ in range(6):
            changes.append((pick(len(loads)), pick(8)))
        changes.append((sooner, pick(8)))
        changes.append((later, pick(8)))

    short = tuple(2 + pick(8) for _ in range(12))
    rush = tuple((pick(5), pick(14)) for _ in range(160))
    return {
        "first": ("quote", (16, 16), offers, tuple(revisions)),
        "second": ("room", 2, rooms, tuple(moves)),
        "third": ("quota", 17, loads, tuple(changes)),
        "adverse": ("quota", 15, short, rush),
    }


def _first(kind, rule, a):
    if kind == "quote":
        need, budget = rule
        for i, (space, price) in enumerate(a):
            if space >= need and price <= budget:
                return i
    elif kind == "room":
        for i in range(len(a) - 1):
            if a[i][1] + rule > a[i + 1][0]:
                return i
    else:
        for i in range(len(a) - 2):
            if a[i] + a[i + 1] + a[i + 2] > rule:
                return i
    return -1


def direct(payload):
    kind, rule, initial, writes = payload
    a = list(initial)
    out = [_first(kind, rule, a)]
    for i, x in writes:
        a[i] = x
        out.append(_first(kind, rule, a))
    return tuple(out)


def _windows(kind, rule, a):
    if kind == "quote":
        need, budget = rule

        def match(j):
            space, price = a[j]
            return space >= need and price <= budget

        return 1, match
    if kind == "room":
        return 2, lambda j: a[j][1] + rule > a[j + 1][0]
    return 3, lambda j: a[j] + a[j + 1] + a[j + 2] > rule


def strong(payload):
    """Maintain every match bit as a byte, searching via the native finder."""
    kind, rule, initial, writes = payload
    a = list(initial)
    width, match = _windows(kind, rule, a)
    back = width - 1
    n = max(0, len(a) - back)
    flags = bytearray(map(match, range(n)))
    find = flags.find
    hit = find(1)
    out = [hit]
    for i, x in writes:
        a[i] = x
        if back:
            left = i - back
            for j in range(0 if left < 0 else left, i + 1 if i < n else n):
                flags[j] = match(j)
        else:
            flags[i] = match(i)
        if hit < 0 or i < hit + width:
            hit = find(1)
        out.append(hit)
    return tuple(out)


def optimized(payload):
    """Index only starts reached by a single forward search over current data."""
    kind, rule, initial, writes = payload
    a = list(initial)
    width, match = _windows(kind, rule, a)
    back = width - 1
    n = max(0, len(a) - back)
    flags = bytearray(n)
    find = flags.find
    unseen = (j for j in range(n) if match(j))
    hit = next(unseen, -1)
    if hit < 0:
        end = n
    else:
        flags[hit] = 1
        end = hit + 1
    edge = end + back
    out = [hit]
    for i, x in writes:
        a[i] = x
        if i < edge:
            if back:
                left = i - back
                for j in range(0 if left < 0 else left, i + 1 if i < end else end):
                    flags[j] = match(j)
            else:
                flags[i] = match(i)
            if hit < 0 or i < hit + width:
                hit = find(1, 0, end)
                if hit < 0 and end < n:
                    # The generator reads previously unseen windows only now.
                    hit = next(unseen, -1)
                    if hit < 0:
                        end = n
                    else:
                        flags[hit] = 1
                        end = hit + 1
                    edge = end + back
        out.append(hit)
    return tuple(out)
