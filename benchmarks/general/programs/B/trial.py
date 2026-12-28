"""Answer overlapping range requests by sharing ordered partial reductions."""


def _queue(rows, lo, hi):
    # The range maps an incoming time t >= 0 to max(t + busy, finish).
    busy = finish = 0
    for release, duration in rows[lo:hi]:
        if finish < release:
            finish = release
        finish += duration
        busy += duration
    return busy, finish


def _then(a, b):
    return a[0] + b[0], max(a[1] + b[0], b[1])


def _lines(text, lo, hi):
    parts = text[lo:hi].split("\n")
    return len(parts) - 1, len(parts[0]), len(parts[-1]), max(map(len, parts))


def _append(a, b):
    breaks, head, tail, width = a
    more, first, last, widest = b
    seam = tail + first
    return breaks + more, head if breaks else seam, last if more else seam, max(width, widest, seam)


def _pressure(samples, lo, hi):
    if lo == hi:
        return None
    low = peak = samples[lo]
    fall = 0
    for x in samples[lo + 1:hi]:
        if x > peak:
            peak = x
        else:
            if x < low:
                low = x
            if peak - x > fall:
                fall = peak - x
    return low, peak, fall


def _follow(a, b):
    return min(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2], a[1] - b[0])


def _operations(kind):
    if kind == "queue":
        return _queue, _then
    if kind == "lines":
        return _lines, _append
    if kind == "pressure":
        return _pressure, _follow
    raise ValueError(kind)


def direct(payload):
    """Scan each requested range independently."""
    kind, data, requests = payload
    scan, _ = _operations(kind)
    return tuple(scan(data, lo, hi) for lo, hi in requests)


def _cached(data, scan, join, group, lo, hi, answers):
    """Fuse the common interval and reuse every repeated left or right edge."""
    core = left = scan(data, lo, hi)
    cursor, right = lo, {}
    for pair in reversed(group):
        a, b = pair
        if a != cursor:
            left = join(scan(data, a, lo), core)
            cursor = a
        if b == hi:
            answers[pair] = left
        else:
            if b not in right:
                right[b] = scan(data, hi, b)
            answers[pair] = join(left, right[b])


def _outward(data, scan, join, group, lo, hi, answers):
    """Stop each outward pass only at a requested boundary."""
    right = {}
    cursor = hi
    for b in sorted({b for _, b in group}):
        if b > cursor:
            piece = scan(data, cursor, b)
            acc = piece if cursor == hi else join(acc, piece)
            right[b] = acc
            cursor = b

    # The reverse walk encounters equal starts together. Keep one left result.
    left = scan(data, lo, hi)
    cursor = lo
    for pair in reversed(group):
        a, b = pair
        if a != cursor:
            left = join(scan(data, a, cursor), left)
            cursor = a
        answers[pair] = left if b == hi else join(left, right[b])


def _batch(payload, summarize):
    kind, data, requests = payload
    scan, join = _operations(kind)
    # Sorting distinct requests also makes equal left boundaries adjacent.
    answers = dict.fromkeys(requests)
    ordered = sorted(answers)
    n = len(ordered)
    if n == len(requests):
        last = 0
        for a, b in ordered:
            if a < last:
                break
            last = b
        else:
            return tuple(scan(data, a, b) for a, b in requests)

    i = 0
    while i < n:
        lo, hi = ordered[i]
        j = i + 1
        # Each group has a nonempty intersection. Empty requests stand alone.
        while j < n:
            a, b = ordered[j]
            if a >= hi or a == b:
                break
            lo = a
            if b < hi:
                hi = b
            j += 1
        if j == i + 1:
            answers[ordered[i]] = scan(data, lo, hi)
        else:
            summarize(data, scan, join, ordered[i:j], lo, hi, answers)
        i = j
    return tuple(map(answers.__getitem__, requests))


def strong(payload):
    """Use exact memoization for entire requests, shared cores and whole edges."""
    return _batch(payload, _cached)


def optimized(payload):
    """Also share the work inside distinct but overlapping edges."""
    return _batch(payload, _outward)


def label():
    return ("Scheduling job ranges around machine changeovers",
            "Measuring lines in text windows around edits",
            "Finding pressure drops around a valve event",
            "Measuring separate short text excerpts")


def _draws(seed):
    # A local Park-Miller sequence with integer-only scaling.
    state = 1 + seed % 2147483646

    def draw(n):
        nonlocal state
        state = 48271 * state % 2147483647
        return state * n // 2147483647
    return draw


def _shuffle(items, draw):
    for i in range(len(items) - 1, 0, -1):
        j = draw(i + 1)
        items[i], items[j] = items[j], items[i]
    return tuple(items)


def _windows(size, groups, variants, draw):
    # Each starting point is paired with two candidate stopping points.
    out = []
    width = size // groups
    margin = 2 * width // 5
    for group in range(groups):
        start = group * width
        ends = [start + width - draw(margin) for _ in range(variants)]
        for i, end in enumerate(ends):
            a = start + draw(margin)
            out.append((a, end))
            out.append((a, ends[i - 1]))
    return _shuffle(out, draw)


def _document(size, draw):
    rows = []
    remaining = size
    while remaining > 0:
        width = 8 + draw(73)
        rows.append((("item-" + str(draw(100000)) + " ") * 12)[:width])
        remaining -= width + 1
    return ("\n".join(rows) + "\n")[:size]


def cases(seed):
    draw = _draws(seed)
    queue = []
    release = 0
    for _ in range(384):
        release += draw(23)
        queue.append((release, 1 + draw(20)))
    first = ("queue", tuple(queue), _windows(len(queue), 2, 14, draw))

    text = _document(32768, draw)
    second = ("lines", text, _windows(len(text), 2, 18, draw))

    pressure = []
    level = 500
    for _ in range(352):
        level = max(0, level + draw(31) - 15)
        pressure.append(level)
    third = ("pressure", tuple(pressure), _windows(len(pressure), 1, 13, draw))

    excerpts = [(a + draw(8), a + 12 + draw(12)) for a in range(0, 3072, 48)]
    adverse = ("lines", _document(3072, draw), _shuffle(excerpts, draw))
    return {"first": first, "second": second, "third": third, "adverse": adverse}
