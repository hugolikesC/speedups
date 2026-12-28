"""Filter interleaved records by trying a previously failed rule first."""

from itertools import islice
from operator import le
from random import Random


def label():
    return (
        "Hide routine messages from interleaved production logs",
        "Clip tracked positions to a convex map region",
        "Check worker resource demands against capacity limits",
        "Check mostly compliant demands from changing workers",
    )


# A witness is a forbidden phrase, a violated half-plane or a resource index.
# None means that every rule passed.
def _message(rules, text, hint):
    if hint is not None and hint in text:
        return hint
    for phrase in rules:
        if phrase in text:
            return phrase
    return None


def _point(rules, point, hint):
    x, y = point
    if hint is not None:
        a, b, c = hint
        if a * x + b * y > c:
            return hint
    for plane in rules:
        a, b, c = plane
        if a * x + b * y > c:
            return plane
    return None


def _demand(rules, demand, hint):
    if hint is not None and demand[hint] > rules[hint]:
        return hint
    for i, cap in enumerate(rules):
        if demand[i] > cap:
            return i
    return None


def _search(op):
    if op == "message":
        return _message
    if op == "point":
        return _point
    if op == "demand":
        return _demand
    raise ValueError(op)


def _plain(op, rules, rows):
    if op == "demand":
        return tuple(all(map(le, values, rules)) for _, values in rows)
    keep = []
    if op == "message":
        for _, text in rows:
            for phrase in rules:
                if phrase in text:
                    keep.append(False)
                    break
            else:
                keep.append(True)
    elif op == "point":
        for _, (x, y) in rows:
            for a, b, c in rules:
                if a * x + b * y > c:
                    keep.append(False)
                    break
            else:
                keep.append(True)
    else:
        raise ValueError(op)
    return tuple(keep)


def direct(payload):
    return _plain(*payload)


def strong(payload):
    """Remember the last failing rule across the entire stream."""
    op, rules, rows = payload
    find = _search(op)
    hint = None
    keep = []
    for _, item in rows:
        failed = find(rules, item, hint)
        if failed is not None:
            hint = failed
        keep.append(failed is None)
    return tuple(keep)


def optimized(payload):
    """Use source-local hints. Ignore collisions because every hint is retested."""
    op, rules, rows = payload
    if len(rows) < 32 or len(rules) < 4:
        return direct(payload)
    find = _search(op)
    slots = [None] * 128
    keep = []
    stream = iter(rows)
    for batch in (islice(stream, 32), stream):
        for source, item in batch:
            slot = source & 127
            failed = find(rules, item, slots[slot])
            if failed is not None:
                slots[slot] = failed
            keep.append(failed is None)
        if len(keep) == 32 and sum(keep) >= 24:
            return tuple(keep) + _plain(op, rules, stream)
    return tuple(keep)


def _sources(draw, count, max_burst):
    # Interleave short runs from independently numbered producers.
    ids = [draw(1 << 30) for _ in range(count)]
    left = 512
    while left:
        i = draw(count)
        burst = min(left, 1 + draw(max_burst))
        left -= burst
        for _ in range(burst):
            yield i, ids[i]


def _messages(draw):
    rules = (
        "cache hit", "tile decoded", "page queued", "queue empty", "buffer ready",
        "batch started", "preview built", "layer saved", "draft opened", "font loaded",
        "canvas cleared", "frame drawn", "part copied", "path resolved", "scene loaded",
        "image scaled", "stage entered", "frame queued", "job resumed", "item indexed",
        "chunk read", "task assigned", "page printed", "panel ready", "batch ended",
        "layout ready", "tile merged", "file closed", "line wrapped", "block marked",
        "image rotated", "page stored", "index loaded", "view refreshed", "job queued",
        "image written", "job started", "object loaded", "export running", "page mapped",
    )
    usual = [rules[draw(len(rules))] for _ in range(18)]
    rows = []
    for i, source in _sources(draw, len(usual), 2):
        event = usual[i]
        mode = draw(100)
        if mode < 6:
            event = "operator note"
        elif mode < 10:
            event = rules[draw(len(rules))]
        elif mode < 17:
            event += " after " + rules[draw(len(rules))]
        rows.append((source, f"batch {draw(1000)} item {len(rows)} - {event}"))
    return "message", rules, tuple(rows)


def _points(draw):
    # Integer half-planes tangent to a disk, using rational unit normals.
    r = 10000 + draw(1000)
    edges = []
    for quarter in range(4):
        for t in range(12):
            a, b = 144 - t * t, 24 * t
            for _ in range(quarter):
                a, b = -b, a
            edges.append((a, b, r * (144 + t * t)))
    tracks = [(edges[draw(len(edges))], draw(1001) - 500) for _ in range(20)]
    rows = []
    for i, source in _sources(draw, len(tracks), 3):
        (a, b, c), offset = tracks[i]
        scale = c // r
        along = offset + draw(241) - 120
        radius = r - 100 if draw(100) < 6 else r + 5 + draw(71)
        x = (a * radius - b * along) // scale
        y = (b * radius + a * along) // scale
        rows.append((source, (x, y)))
    return "point", tuple(edges), tuple(rows)


def _demands(draw, workers, overload):
    caps = tuple(200 + draw(1800) for _ in range(48))
    tight = [draw(len(caps)) for _ in range(workers)]
    rows = []
    for i, source in _sources(draw, workers, 4):
        values = [draw(cap + 1) for cap in caps]
        if draw(100) < overload:
            j = tight[i] if draw(100) < 96 else draw(len(caps))
            values[j] = caps[j] + 1 + draw(100)
            if draw(100) < 8:
                j = draw(len(caps))
                values[j] = caps[j] + 1
        rows.append((source, tuple(values)))
    return "demand", caps, tuple(rows)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {
        "first": _messages(draw),
        "second": _points(draw),
        "third": _demands(draw, 16, 96),
        "adverse": _demands(draw, 400, 5),
    }
