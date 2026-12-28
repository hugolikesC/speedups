"""Recover the six label templates resident on each printer at a batch cut."""

from bisect import bisect_left
from random import Random


def label():
    return ("Label printer cache contents at packing batch handoffs",
            "Separate acceptance checks during a rolling printer upgrade")


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def load(base):
        available = list(range(base, base + 12))
        return tuple(available.pop(draw(len(available))) for _ in range(1 + draw(6)))

    # Print lanes work at different rates. Each lane requests its own history.
    events = []
    for lane in range(10):
        tick = draw(30)
        for batch in range(4):
            if batch == 0 or draw(4) == 0:
                base = 12 * draw(8)
                profile = load(base)
                current = profile[0]
                tick += 1 + draw(10)
                events.append((tick, lane, True, profile, False))
            count = 22 + draw(13)
            for i in range(count):
                if draw(3):
                    current = base + draw(12)
                tick += 1 + draw(9)
                events.append((tick, lane, False, current, i == count - 1))
    rows = []
    reports = [[] for _ in range(10)]
    for _, lane, reset, arg, handoff in sorted(events):
        rows.append((lane, reset, arg))
        if handoff:
            reports[lane].append((len(rows), lane))
    reads = tuple(r for group in reports for r in group)
    ordinary = ("menu", tuple(rows), reads)

    # Bring up one printer at a time. Other printers continue to run orders.
    log = []
    pending = list(range(32))
    checks = [None] * len(pending)
    while pending:
        lane = pending.pop(draw(len(pending)))
        for _ in range(14 + draw(13)):
            log.append((draw(32), False, draw(96)))
        base = 12 * draw(8)
        log.append((lane, True, load(base)))
        for _ in range(2 + draw(5)):
            for _ in range(draw(4)):
                other = (lane + 1 + draw(31)) % 32
                log.append((other, False, draw(96)))
            log.append((lane, False, base + draw(12)))
        checks[lane] = (len(log), lane)
    adverse = ("menu", tuple(log), tuple(checks))
    return {"ordinary": ordinary, "adverse": adverse}


def _read(rows, key, stop, positions):
    """Find the newest six distinct references, never crossing a load."""
    hot = []
    cursor = stop
    while cursor:
        cursor -= 1
        if positions is None:
            entry = rows[cursor]
            if entry[0] != key:
                continue
        else:
            entry = rows[positions[cursor]]
        arg = entry[2]
        if entry[1]:
            for template in arg:
                if template not in hot:
                    hot.append(template)
                    if len(hot) == 6:
                        break
            break
        if arg not in hot:
            hot.append(arg)
            if len(hot) == 6:
                break
    return tuple(hot), stop - cursor


def special(payload):
    """Get printer histories in request order. Build an index only on demand."""
    kind, rows, reads = payload
    if kind != "menu":
        raise ValueError("expected a move-to-front log")
    result = []
    visited = 0
    index = None
    for i, (cut, key) in enumerate(reads):
        if index is None and visited >= len(rows) and i + 1 < len(reads):
            index = {k: [] for _, k in reads[i:]}
            for p, entry in enumerate(rows):
                offsets = index.get(entry[0])
                if offsets is not None:
                    offsets.append(p)
        if index is None:
            value, cost = _read(rows, key, cut, None)
            visited += cost
        else:
            offsets = index[key]
            value, _ = _read(rows, key, bisect_left(offsets, cut), offsets)
        result.append(value)
    return tuple(result)
