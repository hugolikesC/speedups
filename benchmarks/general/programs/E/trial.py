"""Exact batch reduction of signed ranges in three different applications."""

from math import isqrt
from operator import mul
from random import Random


def _energy(samples, start, stop):
    block = samples[start:stop]
    return sum(map(mul, block, block))


def _markup(paragraphs, start, stop):
    # ASCII, HTML quote escaping, one <p>...</p> and a newline per paragraph.
    text = "".join(paragraphs[start:stop])
    return (len(text) + 8 * (stop - start) + 4 * text.count("&")
            + 3 * (text.count("<") + text.count(">"))
            + 5 * (text.count('"') + text.count("'")))


def _link(a, b):
    x = b[0] - a[0]
    y = b[1] - a[1]
    return isqrt(x * x + y * y)


def _distance(points, start, stop):
    # A half-open range of edges from point start to point stop.
    x, y = points[start]
    total = 0
    for i in range(start + 1, stop + 1):
        u, v = points[i]
        dx, dy = u - x, v - y
        total += isqrt(dx * dx + dy * dy)
        x, y = u, v
    return total


def _trip(points, path):
    previous = None
    total = 0
    for a, b in path:
        if previous is not None:
            total += _link(points[previous], points[a])
        total += _distance(points, a, b) if a <= b else _distance(points, b, a)
        previous = b
    return total


def direct(payload):
    """Process each original request in its own application."""
    kind, data, requests = payload
    result = []
    if kind == "signal":
        for start, width, stride, taps in requests:
            value = 0
            for weight in taps:
                if weight:
                    value += weight * _energy(data, start, start + width)
                start += stride
            result.append(value)
    elif kind == "book":
        for old, new in requests:
            before = sum(_markup(data, a, b) for a, b in old)
            after = sum(_markup(data, a, b) for a, b in new)
            result.append(after - before)
    elif kind == "trail":
        for old, new in requests:
            result.append(_trip(data, new) - _trip(data, old))
    else:
        raise ValueError("unknown application")
    return tuple(result)


def _compile(kind, data, requests):
    """Translate requests to a constant and signed half-open ranges."""
    jobs = []
    if kind == "signal":
        for start, width, stride, taps in requests:
            runs = []
            for w in taps:
                if w and width:
                    runs.append((start, start + width, w))
                start += stride
            jobs.append((0, runs))
        return _energy, jobs
    if kind == "book":
        for old, new in requests:
            runs = [(a, b, -1) for a, b in old if a < b]
            runs.extend((a, b, 1) for a, b in new if a < b)
            jobs.append((0, runs))
        return _markup, jobs
    if kind == "trail":
        for old, new in requests:
            runs = []
            offset = 0
            for path, sign in ((old, -1), (new, 1)):
                previous = None
                for a, b in path:
                    if previous is not None:
                        offset += sign * _link(data[previous], data[a])
                    if a < b:
                        runs.append((a, b, sign))
                    elif a > b:
                        runs.append((b, a, sign))
                    previous = b
            jobs.append((offset, runs))
        return _distance, jobs
    raise ValueError("unknown application")


def _covered(data, measure, jobs):
    """A compressed prefix index over the union of referenced ranges."""
    index = {}
    for _, runs in jobs:
        for a, b, _ in runs:
            index[a] = index.get(a, 0) + 1
            index[b] = index.get(b, 0) - 1

    live = previous = total = 0
    for x in sorted(index):
        if live:
            total += measure(data, previous, x)
        live += index[x]
        index[x] = total
        previous = x

    answers = []
    for value, runs in jobs:
        for a, b, weight in runs:
            value += weight * (index[b] - index[a])
        answers.append(value)
    return tuple(answers)


def strong(payload):
    """Share each covered input position between all requests."""
    kind, data, requests = payload
    measure, jobs = _compile(kind, data, requests)
    return _covered(data, measure, jobs)


def _mixed(jobs):
    for _, runs in jobs:
        if runs:
            positive = runs[0][2] > 0
            for _, _, weight in runs:
                if (weight > 0) != positive:
                    return True
    return False


def _sweep(data, measure, jobs):
    """Skip a span exactly when its coefficient is zero in every answer."""
    if not _mixed(jobs):
        return _covered(data, measure, jobs)
    answers = []
    events = []
    for q, (offset, runs) in enumerate(jobs):
        answers.append(offset)
        for a, b, weight in runs:
            events.append((a, q, weight))
            events.append((b, q, -weight))
    events.sort()

    weights = [0] * len(jobs)
    active = previous = prefix = 0
    for x, q, change in events:
        if active and previous < x:
            prefix += measure(data, previous, x)
        # Each range contributes weight * (prefix[stop] - prefix[start]).
        answers[q] -= change * prefix
        before = weights[q]
        after = before + change
        weights[q] = after
        if not before:
            active += 1
        elif not after:
            active -= 1
        previous = x
    return tuple(answers)


def optimized(payload):
    """Plan once for this batch, with no state retained between calls."""
    kind, data, requests = payload
    measure, jobs = _compile(kind, data, requests)
    return _sweep(data, measure, jobs)


def label():
    return ("Transient filters on rolling audio energy",
            "HTML export size changes for revised booklets",
            "Length changes for rerouted trail itineraries",
            "Dense smoothing filters on rolling audio energy")


def cases(seed):
    rng = Random(seed)
    samples = tuple(rng.randrange(-32768, 32768) for _ in range(16384))
    filters = ((-1, 0, 1), (1, -2, 1), (-1, -2, 0, 2, 1), (1, -3, 3, -1))
    transient = tuple((1260 * i + rng.randrange(64), 1024 + rng.randrange(384),
                       rng.randrange(2, 12), rng.choice(filters)) for i in range(12))

    colors = ("ochre", "violet", "teal", "slate", "sand")
    paragraphs = tuple(
        f'Part {i} <{rng.choice(colors)}> uses {rng.randrange(2, 80)} panels '
        f'and {rng.randrange(2, 90)} clips. Check the "left" & "right" marks.'
        for i in range(1536))
    shifts = (-3, -2, -1, 1, 2, 3)
    booklets = []
    for _ in range(6):
        old, new = [], []
        for chapter in range(6):
            a = chapter * 256 + rng.randrange(6, 15)
            b = (chapter + 1) * 256 - rng.randrange(6, 15)
            old.append((a, b))
            new.append((a + rng.choice(shifts), b + rng.choice(shifts)))
        rng.shuffle(new)
        inset = rng.randrange(1530)
        new.append((inset, inset + rng.randrange(2, 6)))
        booklets.append((tuple(old), tuple(new)))

    points = [(0, 0)]
    for _ in range(3000):
        x, y = points[-1]
        points.append((x + rng.randrange(-24, 25), y + rng.randrange(-24, 25)))
    trips = []
    for _ in range(3):
        old, new = [], []
        for leg in range(5):
            a = leg * 600 + rng.randrange(12, 24)
            b = (leg + 1) * 600 - rng.randrange(12, 24)
            old.append((a, b))
            u, v = a + rng.choice(shifts), b + rng.choice(shifts)
            new.append((u, v) if rng.randrange(2) else (v, u))
        rng.shuffle(new)
        trips.append((tuple(old), tuple(new)))

    smoothing = tuple((60 * i + rng.randrange(12), rng.randrange(80, 120),
                       rng.randrange(1, 4), (-3, 12, 17, 12, -3)) for i in range(64))
    return {
        "first": ("signal", samples, transient),
        "second": ("book", paragraphs, tuple(booklets)),
        "third": ("trail", tuple(points), tuple(trips)),
        "adverse": ("signal", samples[:4096], smoothing),
    }
