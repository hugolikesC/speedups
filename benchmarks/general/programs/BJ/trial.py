"""Static ordered range queries with composable summaries."""

from random import Random


def label():
    return (
        "Completion and worst lateness for production runs",
        "Maximum contiguous excess in sensor windows",
        "Apply ordered monochrome stencils to display rows",
        "Short stencil selections from a longer edit log",
    )


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def ranges(n, count, context):
        queries = []
        for _ in range(count):
            a, b = pick(n), pick(n)
            queries.append((min(a, b), max(a, b), context()))
        return tuple(queries)

    def pixels():
        return (pick(1 << 32) << 32) | pick(1 << 32)

    def stencil():
        mark = ((1 << (1 + pick(8))) - 1) << pick(57)
        keep = (1 << 64) - 1
        if pick(3):
            keep ^= mark
        return keep, mark & pixels()

    jobs = []
    for _ in range(80):
        release = pick(400)
        jobs.append((release, 1 + pick(24), release + pick(350)))
    production = ("schedule", tuple(jobs), ranges(80, 512, lambda: pick(500)))
    samples = tuple(pick(81) - 40 for _ in range(96))
    signal = ("peak", samples, ranges(96, 640, lambda: None))
    screen = ("stencil", tuple(stencil() for _ in range(112)), ranges(112, 640, pixels))
    log = tuple(stencil() for _ in range(384))
    small = []
    for _ in range(480):
        start = pick(len(log))
        end = min(len(log) - 1, start + pick(4))
        small.append((start, end, pixels()))
    return {"first": production, "second": signal, "third": screen,
            "adverse": ("stencil", log, tuple(small))}


def direct(payload):
    kind, data, requests = payload
    out = []
    if kind == "schedule":
        for lo, hi, t in requests:
            release, duration, due = data[lo]
            t = max(t, release) + duration
            late = t - due
            for release, duration, due in data[lo + 1:hi + 1]:
                t = max(t, release) + duration
                late = max(late, t - due)
            out.append((t, late))
    elif kind == "peak":
        for lo, hi, _ in requests:
            best = running = 0
            for sample in data[lo:hi + 1]:
                running += sample
                if running < 0:
                    running = 0
                elif running > best:
                    best = running
            out.append(best)
    else:
        for lo, hi, row in requests:
            for keep, toggle in data[lo:hi + 1]:
                row = (row & keep) ^ toggle
            out.append(row)
    return tuple(out)


# Each application supplies an ordered merge and an evaluator of one or two
# adjacent summaries. Evaluate directly to avoid building an unused final node.
def _schedule(a, b):
    d, f, u, v = a
    e, g, w, z = b
    return d + e, max(f + e, g), max(u, d + w), max(v, f + w, z)


def _finish(a, b, t):
    d, f, u, v = a
    late = max(t + u, v)
    t = max(t + d, f)
    if b is None:
        return t, late
    d, f, u, v = b
    return max(t + d, f), max(late, t + u, v)


def _peak(a, b):
    s, p, q, best = a
    t, r, u, other = b
    return s + t, max(p, s + r), max(u, t + q), max(best, other, q + r)


def _maximum(a, b, unused):
    if b is None:
        return a[3]
    return max(a[3], b[3], a[2] + b[1])


def _stencil(a, b):
    return a[0] & b[0], (a[1] & b[0]) ^ b[1]


def _paint(a, b, row):
    row = (row & a[0]) ^ a[1]
    if b is None:
        return row
    return (row & b[0]) ^ b[1]


def _operators(kind, data):
    if kind == "schedule":
        leaves = [(p, r + p, p - h, r + p - h) for r, p, h in data]
        return leaves, _schedule, _finish
    if kind == "peak":
        leaves = []
        for x in data:
            v = max(0, x)
            leaves.append((x, v, v, v))
        return leaves, _peak, _maximum
    return data, _stencil, _paint


def _small(requests):
    # Static batch. Stop checking as soon as any interval exceeds eight items.
    if len(requests) < 8:
        return True
    for lo, hi, _ in requests:
        if hi - lo >= 8:
            return False
    return True


def strong(payload):
    """Compact iterative segment tree. Collect right blocks in reverse order."""
    kind, data, requests = payload
    if _small(requests):
        return direct(payload)
    leaves, join, answer = _operators(kind, data)
    n = len(data)
    tree = [None] * n
    tree.extend(leaves)
    for i in range(n - 1, 0, -1):
        tree[i] = join(tree[2 * i], tree[2 * i + 1])
    out = []
    for lo, hi, context in requests:
        if hi - lo <= 1:
            out.append(answer(leaves[lo], None if lo == hi else leaves[hi], context))
            continue
        l, r = lo + n, hi + n + 1
        left = right = None
        while l < r:
            if l & 1:
                left = tree[l] if left is None else join(left, tree[l])
                l += 1
            if r & 1:
                r -= 1
                right = tree[r] if right is None else join(tree[r], right)
            l >>= 1
            r >>= 1
        if left is None:
            left, right = right, None
        out.append(answer(left, right, context))
    return tuple(out)


def optimized(payload):
    """Disjoint sparse table with a linear-space fallback for sparse workloads."""
    kind, data, requests = payload
    n = len(data)
    if len(requests) < n or n * n.bit_length() > 65536:
        return strong(payload)
    if _small(requests):
        return direct(payload)
    leaves, join, answer = _operators(kind, data)
    # Endpoints with only the low bit different already have singleton halves.
    levels = [leaves, leaves]
    half = 2
    while half < n:
        row = [None] * n
        for mid in range(half, n, 2 * half):
            acc = row[mid - 1] = leaves[mid - 1]
            for i in range(mid - 2, mid - half - 1, -1):
                acc = row[i] = join(leaves[i], acc)
            acc = row[mid] = leaves[mid]
            for i in range(mid + 1, min(mid + half, n)):
                acc = row[i] = join(acc, leaves[i])
        levels.append(row)
        half <<= 1

    out = []
    for lo, hi, context in requests:
        row = levels[(lo ^ hi).bit_length()]
        out.append(answer(row[lo], None if lo == hi else row[hi], context))
    return tuple(out)
