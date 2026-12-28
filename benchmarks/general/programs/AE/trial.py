"""Predict which active constraint might rule out a candidate."""

from random import Random


def label():
    return ("Check component stock for proposed assembly runs",
            "Screen possible meeting times against pooled calendars",
            "Clear a circular part against nearby fixture pins",
            "Check orders with scattered, infrequent stock shortages")


def direct(payload):
    return _ordered(*payload)


def _ordered(kind, rows):
    answers = []
    if kind == "stock":
        for _, quantity, parts in rows:
            for stock, held, units in parts:
                if held + quantity * units > stock:
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
    elif kind == "meeting":
        for _, (start, end), bookings in rows:
            for left, right in bookings:
                if left < end and start < right:
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
    else:
        for _, (x, y, radius), pins in rows:
            for a, b, size in pins:
                dx, dy, gap = a - x, b - y, radius + size
                if dx * dx + dy * dy < gap * gap:
                    break
            else:
                answers.append(True)
                continue
            answers.append(False)
    return tuple(answers)


# Keep full scans specialized. A speculative check uses the same predicate.
def _short(quantity, part):
    stock, held, units = part
    return held + quantity * units > stock


def _shortage(quantity, parts):
    for i, (stock, held, units) in enumerate(parts):
        if held + quantity * units > stock:
            return i
    return -1


def _overlaps(slot, booking):
    return booking[0] < slot[1] and slot[0] < booking[1]


def _conflict(slot, bookings):
    start, end = slot
    for i, (left, right) in enumerate(bookings):
        if left < end and start < right:
            return i
    return -1


def _collides(part, pin):
    x, y, radius = part
    a, b, size = pin
    dx, dy, gap = a - x, b - y, radius + size
    return dx * dx + dy * dy < gap * gap


def _collision(part, pins):
    x, y, radius = part
    for i, (a, b, size) in enumerate(pins):
        dx, dy, gap = a - x, b - y, radius + size
        if dx * dx + dy * dy < gap * gap:
            return i
    return -1


def _rules(kind):
    if kind == "stock":
        return _short, _shortage
    if kind == "meeting":
        return _overlaps, _conflict
    return _collides, _collision


def strong(payload):
    """Try the last failure for this exact class, counted from both ends."""
    kind, rows = payload
    return _last(kind, rows, *_rules(kind))


def _last(kind, rows, reject, find):
    previous = {}
    answers = []
    misses = 0
    stream = iter(rows)
    for group, query, active in stream:
        pair = previous.get(group)
        n = len(active)
        if pair is not None:
            i, tail = pair
            if ((i < n and reject(query, active[i])) or
                    (-tail <= n and n + tail != i and reject(query, active[tail]))):
                answers.append(False)
                misses = 0
                continue
        i = find(query, active)
        if i >= 0:
            previous[group] = (i, i - n)
        answers.append(i < 0)
        misses += 1
        if misses == 32:
            return tuple(answers) + _ordered(kind, stream)
    return tuple(answers)


def optimized(payload):
    """Learn several offsets in each of eight bounded buckets."""
    kind, rows = payload
    return _several(kind, rows, *_rules(kind))


def _several(kind, rows, reject, find):
    buckets = [([], []) for _ in range(8)]
    answers = []
    misses = 0
    stream = iter(rows)
    for group, query, active in stream:
        hot, origins = buckets[group & 7]
        n = len(active)
        for offset in hot:
            if -n <= offset < n and reject(query, active[offset]):
                answers.append(False)
                misses = 0
                break
        else:
            # A miss leaves the ordinary scan intact, including any retests.
            i = find(query, active)
            answers.append(i < 0)
            misses += 1
            if misses == 32:
                return tuple(answers) + _ordered(kind, stream)
            if i < 0:
                continue
            tail = i - n
            for j, (left, right) in enumerate(origins):
                if left == i or right == tail:
                    # The first guess missed. The other coordinate recurred.
                    hot[j] = i if left == i else tail
                    break
            else:
                if len(hot) == 8:
                    del hot[0]
                    del origins[0]
                hot.append(i if 2 * i < n else tail)
                origins.append((i, tail))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def layout(size):
        # The base order is unrelated to how likely a constraint is to fail.
        indexes = list(range(72))
        return tuple(indexes.pop(pick(len(indexes))) for _ in range(size))

    def generate(kind, scattered=False):
        count = 4 if kind == "fixture" else 5
        layouts = (layout(count), layout(count))
        rows = []
        for _ in range(144):
            group = pick(2)
            cut = 24 if group == 0 else 48
            extra = pick(21)
            n = 72 + extra
            positions = tuple(i if i < cut else i + extra for i in layouts[group])
            if kind == "stock":
                query = 7 + pick(3)
                active = [(64 + pick(48), pick(14), 1 + pick(4)) for _ in range(n)]
                if scattered:
                    positions = (pick(n),) if pick(4) == 0 else ()
                for i in positions:
                    held = pick(14)
                    active[i] = (held + 3 + pick(13), held, 1)
            elif kind == "meeting":
                start = 720 + pick(180)
                query = (start, start + 12)
                active = []
                for _ in range(n):
                    left = (420 if pick(2) else 930) + pick(240)
                    active.append((left, left + 10 + pick(25)))
                for j, i in enumerate(positions):
                    left = 720 + j * 36 + pick(5)
                    active[i] = (left, left + 22)
            else:
                query = (pick(31) - 15, pick(31) - 15, 2)
                active = [((1 if pick(2) else -1) * (22 + pick(40)),
                           pick(75) - 37, 1 + pick(5)) for _ in range(n)]
                for j, i in enumerate(positions):
                    active[i] = (8 if j & 1 else -8, 8 if j & 2 else -8, 8)
            rows.append((group, query, tuple(active)))
        return kind, tuple(rows)

    return {"first": generate("stock"), "second": generate("meeting"),
            "third": generate("fixture"), "adverse": generate("stock", True)}
