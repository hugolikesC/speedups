"""Evaluate conjunctions in candidate bands, retaining only the current band."""


def _masked(text, patterns):
    """One source band. Carry each candidate at the last fixed byte tested."""
    n = len(text)
    symbols = [None] * 256
    digits = b"0" * 255 + b"1" + b"0" * 255
    full = (1 << n) - 1
    out = []
    for pattern in patterns:
        m = len(pattern)
        if m > n:
            out.append(-1)
            continue
        if b"?" not in pattern:
            out.append(text.find(pattern))
            continue
        live = full
        last = 0
        for d, byte in enumerate(pattern):
            if byte != 63:
                plane = symbols[byte]
                if plane is None:
                    table = digits[255 - byte:511 - byte]
                    plane = symbols[byte] = int(text.translate(table), 2)
                live = (live >> (d - last)) & plane
                last = d
                if not live:
                    break
        start = n - live.bit_length() - last
        # Empty live gives n-last, which cannot fit a nonempty pattern.
        out.append(start if start + m <= n else -1)
    return tuple(out)


def _ratings(columns, queries, lo, hi):
    """One band of rows, projecting only requested fields and thresholds."""
    size = hi - lo
    prefix = range(min(16, size))
    digits = b"0" * 256 + b"1" * 256
    masks = {}
    out = []
    full = (1 << size) - 1
    for query in queries:
        if not lo and len(query) == 2:
            (a, low), (b, high) = query
            x, y = columns[a], columns[b]
            for i in prefix:
                if x[i] >= low and y[i] >= high:
                    break
            else:
                i = -1
            if i >= 0 or size <= 16:
                out.append(i)
                continue
        elif not lo and size >= 1024:
            # Test a single witness before building large planes.
            for field, minimum in query:
                if columns[field][0] < minimum:
                    break
            else:
                out.append(0)
                continue

        live = full
        for test in query:
            plane = masks.get(test)
            if plane is None:
                field, minimum = test
                if minimum == 0:
                    continue
                table = digits[256 - minimum:512 - minimum]
                plane = masks[test] = int(columns[field][lo:hi].translate(table), 2)
            live &= plane
            if not live:
                break
        out.append(size - live.bit_length() if live else -1)
    return tuple(out)


def _counts(rows, shapes, owned):
    """A band of owned start rows plus enough following rows for all offsets."""
    w, h = len(rows[0]), len(rows)
    raw = b"".join(rows)
    if b"." not in raw:
        return [0] * len(shapes)
    if b"#" not in raw:
        return [max(0, w - max(x for x, _ in shape)) *
                max(0, min(owned, h - max(y for _, y in shape))) for shape in shapes]

    free = int(raw[::-1].translate(bytes.maketrans(b".#", b"10")), 2)
    origins = int((b"0" * (w - 1) + b"1") * h, 2)
    horizontal = {0: free}
    aligned = {(0, 0): free}
    starts = (1 << (owned * w)) - 1
    out = []
    for shape in shapes:
        live = starts
        for point in shape:
            plane = aligned.get(point)
            if plane is None:
                x, y = point
                if x >= w or y >= h:
                    live = 0
                    break
                base = horizontal.get(x)
                if base is None:
                    # A run of w-x ones starting at each row origin.
                    valid = (origins << (w - x)) - origins
                    base = horizontal[x] = (free >> x) & valid
                plane = aligned[point] = base >> (y * w) if y else base
            live &= plane
            if not live:
                break
        out.append(live.bit_count())
    return out


def _bands(queries, pending, total, width, overlap, search, data, answers):
    """Resolve ordered queries in increasing candidate order."""
    for begin in range(0, total, width):
        end = min(total, begin + width + overlap)
        active = (queries[i] for i in pending)
        if search is _masked:
            local = search(data[begin:end], active)
        else:
            local = search(data, active, begin, end)
        remaining = []
        for i, answer in zip(pending, local):
            if answer >= 0:
                answers[i] = begin + answer
            elif end < total:
                remaining.append(i)
        if not remaining:
            break
        pending = remaining


def _scale(base, reach):
    """Round the candidate band up to cover the furthest dependency."""
    return base if reach <= base else 1 << (reach - 1).bit_length()


def improved(payload):
    kind, data, queries = payload
    if not queries:
        return ()
    # A target number of candidate bits per bitmap, not a hard size limit.
    budget = 4096
    if kind == "catalog":
        n = len(data[0])
        if not n:
            return (-1,) * len(queries)
        if n <= budget:
            return _ratings(data, queries, 0, n)
        answers = [-1] * len(queries)
        _bands(queries, range(len(queries)), n, budget, 0, _ratings, data, answers)
        return tuple(answers)
    if kind == "log":
        n = len(data)
        if n <= budget:
            return _masked(data, queries)
        answers = [-1] * len(queries)
        groups = {}
        for i, pattern in enumerate(queries):
            m = len(pattern)
            if m > n:
                continue
            if b"?" not in pattern:
                answers[i] = data.find(pattern)
                continue
            body = pattern.strip(b"?")
            if not body:
                answers[i] = 0
                continue
            if b"?" not in body:
                left = pattern.find(body[:1])
                hit = data.find(body, left, n - m + left + len(body))
                if hit >= 0:
                    answers[i] = hit - left
                continue
            if n - m < 8:
                # Only a few possible starts. Avoid an n-bit pass per byte.
                for pos in range(n - m + 1):
                    for d, v in enumerate(pattern):
                        if v != 63 and data[pos + d] != v:
                            break
                    else:
                        answers[i] = pos
                        break
                continue
            width = _scale(budget, m)
            groups.setdefault(width, []).append(i)
        for width, indices in groups.items():
            overlap = max(len(queries[i]) for i in indices) - 1
            _bands(queries, indices, n, width, overlap, _masked, data, answers)
        return tuple(answers)

    w, h = len(data[0]), len(data)
    if not w:
        return (0,) * len(queries)
    base = max(1, budget // w)
    if h <= base:
        return tuple(_counts(data, queries, h))
    if not any(b"." in row for row in data):
        return (0,) * len(queries)
    if not any(b"#" in row for row in data):
        return tuple(max(0, w - max(x for x, _ in shape)) *
                     max(0, h - max(y for _, y in shape)) for shape in queries)
    answers = [0] * len(queries)
    groups = {}
    for i, shape in enumerate(queries):
        bottom = 0
        for x, y in shape:
            if x >= w or y >= h:
                break
            if y > bottom:
                bottom = y
        else:
            indices, reach = groups.setdefault(_scale(base, bottom + 1), ([], []))
            indices.append(i)
            reach.append(bottom)
    for width, (indices, reach) in groups.items():
        shapes = [queries[i] for i in indices]
        overlap = max(reach)
        for begin in range(0, h, width):
            end = min(h, begin + width + overlap)
            owned = min(width, h - begin)
            counts = _counts(data[begin:end], shapes, owned)
            for i, count in zip(indices, counts):
                answers[i] += count
    return tuple(answers)
