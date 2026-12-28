"""Exact readiness after each independent whole-slot replacement."""

from random import Random


def _in_range(block):
    return min(block) >= -32768 and max(block) <= 32767


def _distinct(assignments):
    return len(set(assignments)) == len(assignments)


def _rule(kind):
    if kind == "pages":
        return str.isprintable
    if kind == "audio":
        return _in_range
    if kind == "roster":
        return _distinct
    raise ValueError(kind)


def _rescan(test, initial, edits):
    current = list(initial)
    out = [all(map(test, current))]
    for i, value in edits:
        current[i] = value
        out.append(all(map(test, current)))
    return tuple(out)


def _incremental(test, initial, edits):
    failed = {i for i, value in enumerate(initial) if not test(value)}
    add, discard = failed.add, failed.discard
    out = [not failed]
    for i, value in edits:
        if test(value):
            discard(i)
        else:
            add(i)
        out.append(not failed)
    return tuple(out)


def _find_failure(test, pending):
    while pending:
        i, value = pending.popitem()
        if not test(value):
            return i
    return -1


def _deferred(test, initial, edits):
    # A known failure certifies the whole answer until its own slot changes.
    pending = dict(enumerate(initial))
    failed = _find_failure(test, pending)
    out = [failed < 0]
    for i, value in edits:
        if failed >= 0 and i != failed:
            pending[i] = value
        elif not test(value):
            failed = i
        elif failed >= 0:
            failed = _find_failure(test, pending)
        out.append(failed < 0)
    return tuple(out)


def direct(payload):
    kind, initial, edits = payload
    return _rescan(_rule(kind), initial, edits)


def strong(payload):
    kind, initial, edits = payload
    return _incremental(_rule(kind), initial, edits)


def optimized(payload):
    kind, initial, edits = payload
    return _deferred(_rule(kind), initial, edits)


def label():
    return ("Printable pages during live document editing",
            "Clipping checks while revising audio blocks",
            "Double bookings during shift roster edits",
            "Short page repairs with no superseded edits")


def _pages(draw):
    n = 24
    lines = ("Check the alignment of the labels on the revised proof. ",
             "Leave room for the caption underneath the illustration. ",
             "Keep the cover and the following pages in the same order. ",
             "Confirm that the legend matches the colors on the map. ")

    def page(invalid=False):
        s = ''.join(lines[draw(4)] for _ in range(10 + draw(4)))
        if invalid:
            p = draw(len(s))
            return s[:p] + '\t' + s[p:]
        return s

    initial = tuple(page() for _ in range(n))
    edits = []
    for _ in range(14):
        # A pasted table has a tab while neighboring text is being revised.
        pasted = draw(n)
        edits.append((pasted, page(True)))
        for _ in range(32 + draw(14)):
            i = (pasted + 1 + draw(4)) % n
            edits.append((i, page()))
        edits.append((pasted, page()))
        for _ in range(3 + draw(6)):
            edits.append((draw(n), page()))
    return "pages", initial, tuple(edits)


def _audio(draw):
    def block(clips):
        samples = [draw(60001) - 30000 for _ in range(64)]
        if clips:
            samples[draw(64)] = (-1 if draw(2) else 1) * (33000 + draw(2000))
        return tuple(samples)

    n = 16
    initial = tuple(block(False) for _ in range(n))
    edits = []
    for _ in range(14):
        # Individual gain previews can overload several blocks at once.
        start = draw(n)
        for _ in range(32 + draw(12)):
            i = (start + draw(6)) % n
            edits.append((i, block(draw(5) < 3)))
        for offset in range(6):
            edits.append(((start + offset) % n, block(False)))
        for _ in range(draw(6)):
            edits.append((draw(n), block(False)))
    return "audio", initial, tuple(edits)


def _roster(draw):
    def shift(conflict):
        # Distinct staff numbers from a cyclic ordering of 257 identifiers.
        base, step = draw(257), 1 + draw(256)
        staff = [(base + j * step) % 257 for j in range(48 + draw(17))]
        if conflict:
            staff[-1] = staff[draw(len(staff) - 1)]
        return tuple(staff)

    n = 28
    initial = tuple(shift(False) for _ in range(n))
    edits = []
    for _ in range(12):
        # Revise a week of shifts, then resolve outstanding conflicts.
        start = draw(n)
        for _ in range(45 + draw(14)):
            i = (start + draw(7)) % n
            edits.append((i, shift(draw(3) == 0)))
        for offset in range(7):
            edits.append(((start + offset) % n, shift(False)))
    return "roster", initial, tuple(edits)


def _repairs(draw):
    n = 23
    initial = tuple(str(draw(10000)) for _ in range(n))
    edits = []
    for _ in range(28):
        first = draw(n)
        edits.append((first, '\t' + str(draw(10000))))
        for offset in range(1, n):
            edits.append(((first + offset) % n, str(draw(10000))))
        edits.append((first, str(draw(10000))))
    return "pages", initial, tuple(edits)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"first": _pages(draw), "second": _audio(draw),
            "third": _roster(draw), "adverse": _repairs(draw)}
