"""Online Boolean screening with text anchors and learned failure periods."""

from itertools import islice
from operator import and_


def _notes(phrases, rows):
    groups = {}
    for phrase in phrases:
        head, space, _ = phrase.partition(" ")
        groups.setdefault(head + space, []).append(phrase)

    def locate(text):
        for head, group in groups.items():
            if head in text:
                for phrase in group:
                    pos = text.rfind(phrase)
                    if pos >= 0:
                        return pos + len(phrase) - len(text) or None
        return False

    # end is a slice endpoint relative to the end of the current report.
    end = None
    out = []
    for text in rows:
        if text.endswith(phrases, 0, end):
            out.append(False)
        else:
            found = locate(text)
            if found is False:
                out.append(True)
            else:
                end = found
                out.append(False)
    return tuple(out)


def _learn(rows, n, first, out):
    """Observe a bounded prefix. Return the next cycle of candidate indices."""
    last = [-1] * n
    votes = [0] * (n + 1)
    history = []
    for t, row in enumerate(islice(rows, 2 * n + 5)):
        i = first(row)
        out.append(i is None)
        history.append(i)
        if i is not None:
            lag = t - last[i]
            seen = last[i] >= 0
            last[i] = t
            if seen and lag <= n:
                votes[lag] += 1
                if votes[lag] >= 4 and 2 * votes[lag] >= t + 1 - lag:
                    return history[-lag:]
    return None


def _calendar(busy, rows):
    order = range(len(busy))

    def first(request):
        for i in order:
            if busy[i] & request[i]:
                return i

    out = []
    ring = _learn(rows, len(busy), first, out)
    if ring is None:
        out.extend(not any(map(and_, busy, request)) for request in rows)
        return tuple(out)

    phase = 0
    period = len(ring)
    for request in rows:
        i = ring[phase]
        if i is not None and busy[i] & request[i]:
            out.append(False)
        else:
            i = first(request)
            if i is not None:
                ring[phase] = i
            out.append(i is None)
        phase += 1
        if phase == period:
            phase = 0
    return tuple(out)


def _inside_limit(planes):
    # Cauchy-Schwarz gives a sufficient test using squared lengths only.
    limit = None
    for a, b, c in planes:
        if c < 0:
            return -1
        length = a * a + b * b
        if length:
            squared = c * c // length
            if limit is None or squared < limit:
                limit = squared
    return limit


def _clip(planes, rows):
    def first(point):
        x, y = point
        for i, (a, b, c) in enumerate(planes):
            if a * x + b * y > c:
                return i

    limit = _inside_limit(planes)
    if limit is None:
        return tuple(True for _ in rows)
    out = []
    indices = _learn(rows, len(planes), first, out)
    if indices is None:
        out.extend(x * x + y * y <= limit or first((x, y)) is None for x, y in rows)
        return tuple(out)

    ring = [planes[i] if i is not None else (0, 0, 0) for i in indices]
    phase = 0
    period = len(ring)
    for point in rows:
        x, y = point
        a, b, c = ring[phase]
        if a * x + b * y > c:
            out.append(False)
        elif x * x + y * y <= limit:
            out.append(True)
        else:
            i = first(point)
            if i is not None:
                ring[phase] = planes[i]
            out.append(i is None)
        phase += 1
        if phase == period:
            phase = 0
    return tuple(out)


def competitor(payload):
    kind, rules, rows = payload
    if not rules:
        return tuple(True for _ in rows)
    if kind == "notes":
        return _notes(rules, rows)
    if kind == "clip":
        return _clip(rules, iter(rows))
    if kind == "calendar":
        return _calendar(rules, iter(rows))
    raise ValueError("unknown application")
