"""Online threshold decisions for changing collections of independent records."""

from collections import deque
from random import Random


def _lines(widths):
    # Greedy word wrapping with one blank between words and 24 columns.
    lines = 1
    space = 24
    for width in widths:
        if width > space:
            lines += 1
            space = 24
        space -= width + 1
    return lines


def _on_time(jobs):
    finish = 0
    for release, duration, due in jobs:
        if finish < release:
            finish = release
        finish += duration
        if finish > due:
            return 0
    return 1


def _rough(samples):
    # Flag a trace with mean absolute step of at least 80.
    previous = samples[0]
    change = 0
    for value in samples:
        change += abs(value - previous)
        previous = value
    return int(change >= 80 * (len(samples) - 1))


def _operation(tag):
    if tag == "page":
        return _lines, 8
    if tag == "dispatch":
        return _on_time, 1
    if tag == "sensor":
        return _rough, 1
    raise ValueError(tag)


def _scan(rows, score, cap, target):
    remaining = len(rows) * cap
    total = 0
    if 0 < target <= remaining:
        for row in rows:
            total += score(row)
            remaining -= cap
            if total >= target or total + remaining < target:
                break
    return total >= target


def direct(payload):
    tag, initial, frames = payload
    score, cap = _operation(tag)
    rows = list(initial)
    answers = []
    for edits, target in frames:
        for i, row in edits:
            rows[i] = row
        answers.append(_scan(rows, score, cap, target))
    return tuple(answers)


def strong(payload):
    """Eager incremental total. Keep just the scores after initial evaluation."""
    tag, initial, frames = payload
    score, _ = _operation(tag)
    values = list(map(score, initial))
    total = sum(values)
    answers = []
    for edits, target in frames:
        for i, row in edits:
            value = score(row)
            total += value - values[i]
            values[i] = value
        answers.append(total >= target)
    return tuple(answers)


def optimized(payload):
    """Invalidate exact contributions and spend pending work only on ambiguity."""
    tag, initial, frames = payload
    score, cap = _operation(tag)
    rows = list(initial)
    n = len(rows)
    answers = []
    values = pending = None
    for edits, target in frames:
        if len(edits) >= n:
            # A full batch can pay for discarding the cache. Repeats are legal.
            values = pending = None
            for i, row in edits:
                rows[i] = row
            answers.append(_scan(rows, score, cap, target))
            continue
        if values is None:
            values = [None] * n
            pending = deque(range(n))
            low, high = 0, n * cap
        for i, row in edits:
            rows[i] = row
            old = values[i]
            if old is not None:
                values[i] = None
                low -= old
                high += cap - old
                pending.append(i)
        while low < target <= high:
            i = pending.popleft()
            value = score(rows[i])
            values[i] = value
            low += value
            high -= cap - value
        answers.append(low >= target)
    return tuple(answers)


def label():
    return ("Report line budgets after paragraph edits",
            "Crews meeting deadlines after dispatch changes",
            "Rough sensor traces in a live equipment panel",
            "Fleet deadlines after complete schedule refreshes")


def _row(tag, draw):
    if tag == "page":
        return tuple(2 + draw(12) for _ in range(4 + draw(5)))
    if tag == "dispatch":
        return tuple((8*j + draw(4), 3 + draw(11), 8*j + 16 + draw(6))
                     for j in range(9))
    return bytes(draw(256) for _ in range(14))


def _stream(tag, draw, targets, full=False):
    n = 48 if full else 80
    initial = tuple(_row(tag, draw) for _ in range(n))
    frames = []
    start = draw(n)
    for t in range(12 if full else 40):
        if not t:
            indices = ()
        elif full:
            indices = range(n)
        else:
            # An active group plus occasional changes elsewhere. No duplicate
            # index in a generated batch. All three implementations allow them.
            offset = draw(16)
            indices = tuple((start + (offset + 5*j) % 16) % n for j in range(10))
            if t % 3 == 0:
                indices += ((start + 16 + draw(n-16)) % n,)
        edits = tuple((i, _row(tag, draw)) for i in indices)
        # Two common settings and periodic checks near the decision boundary.
        if full:
            base = targets[0]
        else:
            base = targets[2] if t % 16 == 12 else targets[draw(2)]
        target = base + draw(5) - 2
        frames.append((edits, target))
    return tag, initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    return {"first": _stream("page", draw, (120, 420, 220)),
            "second": _stream("dispatch", draw, (14, 66, 48)),
            "third": _stream("sensor", draw, (16, 66, 46)),
            "adverse": _stream("dispatch", draw, (24,), full=True)}
