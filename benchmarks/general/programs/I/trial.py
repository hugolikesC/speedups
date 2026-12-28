"""Validate a changing collection after every whole-item replacement."""
from random import Random


def _fits(page):
    for row in page:
        if len(row.expandtabs(8)) > 56:
            return False
    return True


def _covered(plan):
    balance, changes = plan
    if balance < 0:
        return False
    for delta in changes:
        balance += delta
        if balance < 0:
            return False
    return True


def _printable(tile):
    return tile.count(b"#") * 4 <= len(tile) * 3


_RULES = {"board": _fits, "stock": _covered, "ink": _printable, "label": bool}


def direct(payload):
    """Recheck the current collection, short-circuiting at the first failure."""
    op, initial, edits = payload
    valid = _RULES[op]
    current = list(initial)
    if valid is bool:
        result = [all(current)]
        for key, value in edits:
            current[key] = value
            result.append(all(current))
    else:
        result = [all(map(valid, current))]
        for key, value in edits:
            current[key] = value
            result.append(all(map(valid, current)))
    return tuple(result)


def _eager(valid, bad, edits, result):
    add, discard = bad.add, bad.discard
    for key, value in edits:
        if valid(value):
            discard(key)
        else:
            add(key)
        result.append(not bad)
    return tuple(result)


def strong(payload):
    """Maintain the exact set of failing positions. One check per new version."""
    op, initial, edits = payload
    valid = _RULES[op]
    bad = {k for k, value in enumerate(initial) if not valid(value)}
    return _eager(valid, bad, edits, [not bad])


def validate_updates(valid, initial, edits, *, make_pending=dict):
    """Report whether every item passes initially and after each replacement."""
    unseen = enumerate(initial)
    blocked = None
    for key, value in unseen:
        if not valid(value):
            blocked = key
            break
    pending = make_pending(unseen)
    result = [blocked is None]
    after_failure = None
    edits = iter(edits)

    for key, value in edits:
        if blocked is None:
            if not valid(value):
                blocked = key
                after_failure = len(result) + 1
        elif key != blocked:
            pending[key] = value
        elif valid(value):
            deferred = len(pending)
            blocked = None
            while pending:
                other, candidate = pending.popitem()
                if not valid(candidate):
                    blocked = other
                    break
            # When all intervening writes went to distinct other keys, this
            # episode paid for buffering and saved no tests. Retire on success.
            if (blocked is None and deferred and after_failure is not None
                    and deferred == len(result) - after_failure):
                result.append(True)
                return _eager(valid, set(), edits, result)
        result.append(blocked is None)
    return tuple(result)


def optimized(payload):
    op, initial, edits = payload
    return validate_updates(_RULES[op], initial, edits)


def label():
    return (
        "Departure boards fitting a tabbed terminal display",
        "Warehouse orders keeping stock nonnegative every day",
        "Halftone tiles satisfying a printer ink coverage limit",
        "Required catalog labels replaced once per translation pass",
    )


def _boards(pick):
    destinations = ("Lakeside", "Blue Hill", "Old Port", "Market", "Central Station")

    def page(number, note=""):
        rows = [f"{8 + i:02d}:{pick(6)}0\tBay {number + 1}\t{destinations[pick(5)]}"
                for i in range(8)]
        if note:
            rows[4 + pick(4)] += " " + note
        return tuple(rows)

    size = 36 + pick(4)
    initial = tuple(page(i) for i in range(size))
    edits = []
    for _ in range(8):
        # A pasted service notice awaits abbreviation while nearby pages
        # receive a stream of updates from the timetable editor.
        i = pick(size - 3)
        edits.append((i, page(i, "Replacement bus from the temporary stop across the square")))
        for _ in range(24 + pick(11)):
            j = i + 1 + pick(3)
            edits.append((j, page(j)))
        edits.append((i, page(i, "Bus at square")))
        j = pick(size)
        edits.append((j, page(j)))
    return "board", initial, tuple(edits)


def _orders(pick):
    def plan(extra=0):
        opening = level = 25 + pick(25)
        flows = []
        for _ in range(14):
            target = 18 + pick(36)
            flows.append(target - level)
            level = target
        flows[6 + pick(8)] -= extra
        return opening, tuple(flows)

    size = 20 + pick(5)
    initial = tuple(plan() for _ in range(size))
    edits = []
    for _ in range(6):
        # Two products have outstanding rush orders. Rebalance nearby
        # product lines, replenish the first, then settle the second.
        a = pick(size)
        b = (a + 1) % size
        edits.extend(((a, plan(60 + pick(12))), (b, plan(54 + pick(8)))))
        lines = 2 + pick(2)
        for _ in range(19 + pick(8)):
            edits.append(((a + 2 + pick(lines)) % size, plan()))
        edits.append((a, plan()))
        for _ in range(12 + pick(6)):
            edits.append(((a + 2 + pick(lines)) % size, plan()))
        edits.append((b, plan()))
        for _ in range(1 + pick(2)):
            edits.append((pick(size), plan()))
    return "stock", initial, tuple(edits)


def _tiles(pick):
    def patch(tone):
        # A slanted fill on a 48 by 32 dot panel, one byte per dot.
        phase = pick(48)
        rows = []
        for y in range(32):
            run = tone + pick(5) - 2
            row = b"#" * run + b"." * (48 - run)
            shift = (phase + y) % 48
            rows.append(row[shift:] + row[:shift])
        return b"".join(rows)

    size = 19 + pick(6)
    initial = tuple(patch(10 + pick(20)) for _ in range(size))
    edits = []
    for _ in range(5):
        # Paint a dark band, then repeatedly lighten its tiles from left
        # to right. A partly corrected band can still exceed the ink limit.
        width = 7 + pick(3)
        start = pick(size - width + 1)
        for tone in range(43 + pick(4), 36, -1):
            for k in range(start, start + width):
                edits.append((k, patch(tone)))
        for k in range(start, start + width):
            edits.append((k, patch(26 + pick(7))))
        for _ in range(1 + pick(2)):
            edits.append((pick(size), patch(10 + pick(20))))
    return "ink", initial, tuple(edits)


def _labels(pick):
    size = 36 + pick(17)
    initial = tuple(f"item {i}" for i in range(size))
    edits = []
    for r in range(5 + pick(3)):
        # One title awaits approval. Each other field changes exactly once.
        head = pick(size)
        edits.append((head, ""))
        for offset in range(1, size + 1):
            key = (head + offset) % size
            edits.append((key, f"line {key} rev {r} v{pick(1000)}"))
    return "label", initial, tuple(edits)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {
        "first": _boards(pick),
        "second": _orders(pick),
        "third": _tiles(pick),
        "adverse": _labels(pick),
    }
