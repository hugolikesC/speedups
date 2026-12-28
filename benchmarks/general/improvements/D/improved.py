"""Offline range reductions by following demand backwards through splices."""

from bisect import bisect_left
from itertools import accumulate
from operator import add


def _flow(data, lo, hi):
    if hi - lo <= 6:
        net = high = 0
        for item in data[lo:hi]:
            net += item
            if net > high:
                high = net
        return net, high
    items = data if lo == 0 and hi == len(data) else data[lo:hi]
    return sum(items), max(accumulate(items, initial=0))


def _merge_flow(x, y):
    top = x[0] + y[1]
    return x[0] + y[0], x[1] if x[1] > top else top


def _fold_flow(items):
    net = high = 0
    for delta, top in items:
        top += net
        if top > high:
            high = top
        net += delta
    return net, high


def _lines(data, lo, hi):
    first = data.find(10, lo, hi)
    if first < 0:
        width = hi - lo
        return 0, width, width, width
    head = first - lo
    if first + 1 == hi:
        return 1, head, 0, head
    parts = data[first + 1:hi].split(b"\n")
    return len(parts), head, len(parts[-1]), max(head, max(map(len, parts)))


def _merge_lines(x, y):
    n, head, tail, width = x
    m, first, last, widest = y
    cross = tail + first
    return n + m, head if n else cross, last if m else cross, max(width, widest, cross)


def _fold_lines(items):
    n = head = tail = width = 0
    for m, first, last, widest in items:
        cross = tail + first
        if not n:
            head = cross
        if cross > width:
            width = cross
        if widest > width:
            width = widest
        tail = last if m else cross
        n += m
    return n, head, tail, width


def _peak(data, lo, hi):
    if hi - lo <= 1:
        return abs(data[lo]) if lo < hi else 0
    items = data if lo == 0 and hi == len(data) else data[lo:hi]
    return max(max(items), -min(items))


def _fold_peak(items):
    return max(items, default=0)


def _rejects(data, lo, hi):
    return hi - lo - data.count(0, lo, hi)


def _operations(tag):
    if tag == "flow":
        return _flow, _merge_flow, _fold_flow, 64
    if tag == "lines":
        return _lines, _merge_lines, _fold_lines, 512
    if tag == "peak":
        return _peak, max, _fold_peak, 96
    if tag == "rejects":
        return _rejects, add, sum, 2048
    raise ValueError(tag)


def _plain(data, jobs, scan):
    answers = []
    writable = False
    for changes, lo, hi in jobs:
        for a, b, patch in changes:
            if a == 0 and b == len(data):
                data, writable = patch, False
            elif a != b or patch:
                if not writable:
                    data = bytearray(data) if isinstance(data, bytes) else list(data)
                    writable = True
                data[a:b] = patch
        answers.append(scan(data, lo, hi))
    return tuple(answers)


def _copy_volume(data, jobs):
    """Count units that a copy-on-write buffer would have to duplicate."""
    size = len(data)
    writable = False
    copies = 0
    for edits, _, _ in jobs:
        for a, b, patch in edits:
            if a == 0 and b == size:
                size = len(patch)
                writable = False
            elif a != b or patch:
                if not writable:
                    copies += size
                    writable = True
                size += len(patch) - (b - a)
    return copies


def _sweep(data, jobs, scan, join, fold):
    """Trace later windows back to their sources, then replay by slot index."""
    # edges[p] separates slots p and p+1. The two exterior regions never
    # need a value. Store each coordinate plus a common translation.
    edges = []
    need = [False]
    bias = 0
    log = []

    def cut(x):
        p = bisect_left(edges, x)
        if p == len(edges) or edges[p] != x:
            active = need[p]
            edges.insert(p, x)
            need.insert(p, active)
            # Undo this split after its last user has finished.
            log.append((p + 1, -1, active))
        return p + 1

    for changes, lo, hi in reversed(jobs):
        if lo < hi:
            i = cut(lo + bias)
            j = cut(hi + bias)
            need[i:j] = [True] * (j - i)
            log.append((i, j, None))
        else:
            log.append((0, 0, None))

        for a, b, patch in reversed(changes):
            if not edges or (a == b and not patch):
                continue
            x = a + bias
            if x >= edges[-1]:
                continue
            size = len(patch)
            y = x + size
            delta = b - a - size
            if y <= edges[0]:
                bias -= delta
                continue

            # A splice strictly inside a single region either disappears
            # or becomes one instruction combining its two flanks.
            p = bisect_left(edges, x)
            if y < edges[p]:
                if delta:
                    if p < len(edges) - p:
                        edges[:p] = [pos - delta for pos in edges[:p]]
                        bias -= delta
                        x -= delta
                    else:
                        edges[p:] = [pos + delta for pos in edges[p:]]
                if need[p]:
                    middle = scan(patch, 0, size) if size else None
                    if b > a:
                        edges[p:p] = [x, x + b - a]
                        need[p:p] = [True, False]
                        log.append((p, -3, middle))
                    else:
                        edges.insert(p, x)
                        need.insert(p, True)
                        log.append((p, -2, middle))
                continue

            # Patch endpoints can meet or enclose arbitrarily many cuts.
            # Consume these slots now, saving just their summaries.
            i = cut(x)
            j = cut(y) if size else i
            parts = [scan(patch, edges[k - 1] - x, edges[k] - x) if need[k] else None
                     for k in range(i, j)]
            log.append((i, i + (b > a), parts))
            need[i:j] = [False] if b > a else []
            if delta:
                if i < len(edges) - j:
                    edges[:i] = [pos - delta for pos in edges[:i]]
                    bias -= delta
                else:
                    edges[j:] = [pos + delta for pos in edges[j:]]
            edges[i:j] = [b + bias] if b > a else []

    values = [scan(data, edges[k - 1] - bias, edges[k] - bias) if active else None
              for k, active in enumerate(need)]
    answers = []
    for i, j, arg in reversed(log):
        if j == -1:
            right = values.pop(i)
            values[i - 1] = join(values[i - 1], right) if arg else None
        elif j < 0:
            # Fuse two or three old slots back into a single live region.
            left = values[i]
            if arg is not None:
                left = join(left, arg)
            values[i:i - j] = [join(left, values[i - j - 1])]
        elif arg is None:
            answers.append(values[i] if j == i + 1 else fold(values[i:j]))
        else:
            values[i:j] = arg
    return tuple(answers)


def improved(payload):
    tag, data, jobs = payload
    if jobs and len(jobs[0]) == 5:
        jobs = tuple((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in jobs)
    if tag == "rejects" and not any(edits for edits, _, _ in jobs):
        return tuple(hi - lo - data.count(0, lo, hi) for _, lo, hi in jobs)
    scan, join, fold, cost = _operations(tag)
    # Bound possible repeated volume by excluding the largest selection.
    work = len(jobs)
    total = longest = 0
    for edits, lo, hi in jobs:
        work += len(edits)
        total += hi - lo
        if hi - lo > longest:
            longest = hi - lo
    budget = work * (cost + work // 16)
    if total - longest < budget:
        # Short, even disjoint reads can still share the benefit of
        # avoiding materialization of an entire private edit buffer.
        if work == len(jobs) or _copy_volume(data, jobs) < 4 * budget:
            return _plain(data, jobs, scan)
    return _sweep(data, jobs, scan, join, fold)
