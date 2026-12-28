"""Offline range reduction using endpoint balance and a lazy tree of gaps."""

from bisect import bisect_left


def _jobs(rows, windows, starts, stops, groups):
    left, right = {}, {}
    for i, j in groups:
        pivot = starts[j - 1]
        busy = finish = 0
        at = pivot
        for b in stops[i:j]:
            if b != at:
                for release, cost in rows[at:b]:
                    if release > finish:
                        finish = release
                    finish += cost
                    busy += cost
                right[b] = busy, finish
                at = b
        busy = finish = 0
        at = pivot
        left[pivot] = 0, 0
        for a in reversed(starts[i:j - 1]):
            if a != at:
                for release, cost in reversed(rows[a:at]):
                    busy += cost
                    bound = release + busy
                    if bound > finish:
                        finish = bound
                left[a] = busy, finish
                at = a

    out = []
    for a, b in windows:
        d, f = left[a]
        work, done = right[b]
        carried = f + work
        out.append((d + work, carried if carried > done else done))
    return tuple(out)


def _pressure(values, windows, starts, stops, groups):
    left, right = {}, {}
    for i, j in groups:
        pivot = starts[j - 1]
        low = high = threshold = anchor = values[pivot]
        drop = 0
        at = pivot + 1
        # A one-sample right arm already has a valid summary.
        right[at] = anchor, anchor, 0
        for b in stops[i:j]:
            if b != at:
                for x in values[at:b]:
                    if x > high:
                        high = x
                        threshold = x - drop
                    elif x < threshold:
                        drop = high - x
                        threshold = x
                        if x < low:
                            low = x
                right[b] = low, high, drop
                at = b

        low = high = threshold = anchor
        drop = 0
        at = pivot
        left[pivot] = anchor, anchor, 0
        for a in reversed(starts[i:j - 1]):
            if a != at:
                for x in reversed(values[a:at]):
                    if x < low:
                        low = x
                        threshold = x + drop
                    elif x > threshold:
                        drop = x - low
                        threshold = x
                        if x > high:
                            high = x
                left[a] = low, high, drop
                at = a

    out = []
    for a, b in windows:
        low, high, drop = left[a]
        floor, peak, fall = right[b]
        across = high - floor
        if fall > drop:
            drop = fall
        out.append((low if low < floor else floor, high if high > peak else peak,
                    across if across > drop else drop))
    return tuple(out)


def _text(text, windows, starts, stops, groups):
    # Place a cut on an actual LF. No line can cross this cut, so each arm
    # only needs the outer line length and a running maximum.
    left, right = {}, {}
    for i, j, cut in groups:
        breaks = head = best = 0
        at = cut
        left[cut] = 0, 0, 0
        for a in reversed(starts[i:j]):
            if a == at:
                continue
            parts = text[a:at].split("\n")
            n = len(parts) - 1
            if n:
                breaks += n
                best = max(best, head + len(parts[-1]), max(map(len, parts)))
                head = len(parts[0])
            else:
                head += at - a
                if head > best:
                    best = head
            left[a] = breaks, head, best
            at = a

        breaks, tail, best = 1, 0, 0
        at = cut + 1
        right[at] = 1, 0, 0
        for b in stops[i:j]:
            if b == at:
                continue
            parts = text[at:b].split("\n")
            n = len(parts) - 1
            if n:
                breaks += n
                best = max(best, tail + len(parts[0]), max(map(len, parts)))
                tail = len(parts[-1])
            else:
                tail += b - at
                if tail > best:
                    best = tail
            right[b] = breaks, tail, best
            at = b

    out = []
    for a, b in windows:
        m, head, h = left[a]
        n, tail, t = right[b]
        out.append((m + n, head, tail, h if h > t else t))
    return tuple(out)


def _queue_range(data, a, b):
    d = f = 0
    for release, cost in data[a:b]:
        if release > f:
            f = release
        f += cost
        d += cost
    return d, f


def _queue_join(x, y):
    return x[0] + y[0], max(x[1] + y[0], y[1])


def _pressure_range(data, a, b):
    if a == b:
        return None
    low = high = threshold = data[a]
    drop = 0
    for x in data[a + 1:b]:
        if x > high:
            high = x
            threshold = x - drop
        elif x < threshold:
            drop = high - x
            threshold = x
            if x < low:
                low = x
    return low, high, drop


def _pressure_join(x, y):
    return min(x[0], y[0]), max(x[1], y[1]), max(x[2], y[2], x[1] - y[0])


def _line_range(data, a, b):
    parts = data[a:b].split("\n")
    return len(parts) - 1, len(parts[0]), len(parts[-1]), max(map(len, parts))


def _line_join(x, y):
    m, first, last, wide = x
    n, head, tail, best = y
    seam = last + head
    return m + n, first if m else seam, tail if n else seam, max(wide, best, seam)


def _tree(data, windows, scan, join, empty):
    """Materialize only dyadic nodes wholly inside some nonempty query."""
    answers = dict.fromkeys(windows)
    cuts = sorted({p for a, b in answers if a < b for p in (a, b)})
    # At least one leaf, even if there are no nonempty windows.
    base = 1 << (max(0, len(cuts) - 2)).bit_length()
    rank = {p: i + base for i, p in enumerate(cuts)}
    nodes = [None] * (base * 2)

    def get(index):
        value = nodes[index]
        if value is None:
            if index >= base:
                i = index - base
                value = scan(data, cuts[i], cuts[i + 1])
            else:
                value = join(get(2 * index), get(2 * index + 1))
            nodes[index] = value
        return value

    for pair in answers:
        a, b = pair
        if a == b:
            answers[pair] = empty
            continue
        lo, hi = rank[a], rank[b]
        front = back = None
        while lo < hi:
            if lo & 1:
                part = get(lo)
                front = part if front is None else join(front, part)
                lo += 1
            if hi & 1:
                hi -= 1
                part = get(hi)
                back = part if back is None else join(part, back)
            lo >>= 1
            hi >>= 1
        if front is None:
            answers[pair] = back
        else:
            answers[pair] = front if back is None else join(front, back)
    # Break the local function's recursive reference before returning.
    del get
    return tuple(map(answers.__getitem__, windows))


def _batch(kind, data, windows, scan, join, empty):
    if len(windows) <= 1:
        return tuple(scan(data, a, b) for a, b in windows)
    starts, stops = zip(*windows)
    starts, stops = sorted(starts), sorted(stops)
    if starts[0] == starts[-1] and stops[0] == stops[-1]:
        return (scan(data, starts[0], stops[0]),) * len(windows)
    groups = []
    checked_empty = False
    i, size = 0, len(windows)
    while i < size:
        # Exactly j starts precede the first unconsumed stop. If the j-th
        # stop is before the next start, these runs close in balance.
        j = bisect_left(starts, stops[i], i)
        if i == j or (j < size and stops[j - 1] >= starts[j]):
            # A tie might conceal an empty range plus a longer crossing one.
            # Only pay to check on the first ambiguous or tangled boundary.
            if not checked_empty:
                proper = tuple(pair for pair in windows if pair[0] != pair[1])
                if len(proper) < size:
                    it = iter(_batch(kind, data, proper, scan, join, empty))
                    return tuple(next(it) if a < b else empty for a, b in windows)
                checked_empty = True
            if stops[j - 1] > starts[j]:
                return _tree(data, windows, scan, join, empty)
        if kind == "lines":
            cut = data.find("\n", starts[j - 1], stops[i])
            if cut < 0:
                # A single unbroken line spanning the union needs no index.
                if i == 0 and j == size and data.find("\n", starts[0], stops[-1]) < 0:
                    return tuple((0, n, n, n) for a, b in windows for n in (b - a,))
                return _tree(data, windows, scan, join, empty)
            groups.append((i, j, cut))
        else:
            groups.append((i, j))
        i = j
    if len(groups) == size:
        return tuple(scan(data, a, b) for a, b in windows)
    if kind == "queue":
        return _jobs(data, windows, starts, stops, groups)
    if kind == "pressure":
        return _pressure(data, windows, starts, stops, groups)
    return _text(data, windows, starts, stops, groups)


def improved(payload):
    kind, data, windows = payload
    if kind == "lines":
        # Spend only bounded work on small excerpts before building an index.
        out = []
        for a, b in windows:
            size = b - a
            if size > 128:
                rest = windows[len(out):] if out else windows
                tail = _batch(kind, data, rest, _line_range, _line_join, (0, 0, 0, 0))
                return tuple(out) + tail if out else tail
            piece = data[a:b]
            if "\n" not in piece:
                out.append((0, size, size, size))
            else:
                head, _, tail = piece.partition("\n")
                h, t = len(head), len(tail)
                if "\n" not in tail:
                    out.append((1, h, t, h if h > t else t))
                else:
                    parts = piece.split("\n")
                    out.append((len(parts) - 1, h, len(parts[-1]), max(map(len, parts))))
        return tuple(out)
    if kind == "queue":
        return _batch(kind, data, windows, _queue_range, _queue_join, (0, 0))
    if kind == "pressure":
        return _batch(kind, data, windows, _pressure_range, _pressure_join, None)
    raise ValueError(kind)
