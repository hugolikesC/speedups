"""Reduce queued revisions by sharing only the demanded source intervals."""

from bisect import bisect_left
from itertools import accumulate
from operator import add
from random import Random


def _flow(items):
    return sum(items), max(accumulate(items, initial=0))


def _flow_join(left, right):
    net, high = left
    shifted = net + right[1]
    return net + right[0], high if high > shifted else shifted


def _lines(items):
    lines = items.split(b"\n")
    return len(lines) - 1, len(lines[0]), len(lines[-1]), max(map(len, lines))


def _lines_join(left, right):
    a, head, tail, widest = left
    b, first, last, width = right
    return (a + b, head if a else head + first, last if b else tail + last,
            max(widest, width, tail + first))


def _peak(items):
    return max(map(abs, items), default=0)


def _rejects(items):
    return len(items) - items.count(0)


def _operations(tag):
    if tag == "flow":
        return _flow, _flow_join, (0, 0)
    if tag == "lines":
        return _lines, _lines_join, (0, 0, 0, 0)
    if tag == "peak":
        return _peak, max, 0
    if tag == "rejects":
        return _rejects, add, 0
    raise ValueError("Unknown reduction")


def _unpack(payload):
    tag, data, jobs = payload
    if jobs and len(jobs[0]) == 5:
        # Also accept a single splice followed by each read.
        jobs = tuple((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in jobs)
    return data, jobs, _operations(tag)


def _plain(data, jobs, scan):
    # Copy once on the first partial edit. A wholesale replacement can
    # always install its source directly.
    mutable = False
    out = []
    for changes, lo, hi in jobs:
        for a, b, patch in changes:
            if a == 0 and b == len(data):
                data, mutable = patch, False
            else:
                if not mutable:
                    data = bytearray(data) if isinstance(data, bytes) else list(data)
                    mutable = True
                data[a:b] = patch
        out.append(scan(data if lo == 0 and hi == len(data) else data[lo:hi]))
    return tuple(out)


def direct(payload):
    data, jobs, ops = _unpack(payload)
    return _plain(data, jobs, ops[0])


def _worth_partitioning(jobs):
    # Cover all surviving earlier reads by an interval. Only its overlap
    # with the next read can possibly save input visits.
    if not 2 <= len(jobs) <= 16:
        return False
    total = biggest = possible = left = right = edits = 0
    for changes, lo, hi in jobs:
        edits += len(changes)
        if edits > 128:
            return False
        for a, b, patch in changes:
            if left < right and a < right:
                delta = len(patch) - (b - a)
                if a <= left:
                    left = max(left, b) + delta
                right = a if b >= right else right + delta
        width = hi - lo
        total += width
        if width > biggest:
            biggest = width
        if width:
            if left >= right:
                left, right = lo, hi
            else:
                possible += max(0, min(hi, right) - max(lo, left))
                left, right = min(left, lo), max(right, hi)
    return min(possible, total - biggest) >= max(64 * (len(jobs) + edits), total // 8)


def _pages(data, width):
    return [[data[i:i + width], None] for i in range(0, len(data), width)]


def _boundary(pages, edges, pos):
    i = bisect_left(edges, pos)
    if edges[i] != pos:
        chunk = pages[i - 1][0]
        off = pos - edges[i - 1]
        pages[i - 1:i] = [[chunk[:off], None], [chunk[off:], None]]
        edges.insert(i, pos)
    return i


def _paged(data, jobs, scan, join, empty):
    # Store physical chunks with cached summaries. Carry untouched pages
    # through shifts. New cuts only invalidate the split page.
    # Byte scans run in bulk. Numeric elements each need arithmetic.
    width = 4096 if isinstance(data, bytes) else 128
    pages = _pages(data, width)
    edges = list(range(0, len(data), width)) + [len(data)]
    out = []
    for changes, lo, hi in jobs:
        for a, b, patch in changes:
            i = _boundary(pages, edges, a)
            j = _boundary(pages, edges, b) if b != a else i
            delta = len(patch) - (b - a)
            if delta:
                edges[j + 1:] = [p + delta for p in edges[j + 1:]]
            if len(patch) <= width:
                pages[i:j] = [[patch, None]] if patch else []
                edges[i + 1:j + 1] = [a + len(patch)] if patch else []
            else:
                pages[i:j] = _pages(patch, width)
                end = a + len(patch)
                edges[i + 1:j + 1] = list(range(a + width, end, width)) + [end]
        answer = None
        if lo < hi:
            i = _boundary(pages, edges, lo)
            j = _boundary(pages, edges, hi)
            for page in pages[i:j]:
                value = page[1]
                if value is None:
                    value = page[1] = scan(page[0])
                answer = value if answer is None else join(answer, value)
        out.append(empty if answer is None else answer)
    return tuple(out)


def strong(payload):
    data, jobs, ops = _unpack(payload)
    if not _worth_partitioning(jobs):
        return _plain(data, jobs, ops[0])
    return _paged(data, jobs, *ops)


def _cut(runs, edges, pos):
    # Edges are live coordinates. Retired pieces have coincident edges
    # but retain their original sources, lengths and earlier readers.
    i = bisect_left(edges, pos)
    if edges[i] != pos:
        data, start, size, mask = runs[i - 1]
        off = pos - edges[i - 1]
        runs[i - 1] = data, start, off, mask
        runs.insert(i, (data, start + off, size - off, mask))
        edges.insert(i, pos)
    return i


def _plan(data, jobs):
    future = (1 << len(jobs)) - 1
    runs = [(data, 0, len(data), future)] if data else []
    edges = [0, len(data)] if data else [0]
    bit = 1
    for changes, lo, hi in jobs:
        for a, b, patch in changes:
            i = _cut(runs, edges, a)
            j = _cut(runs, edges, b) if a != b else i
            if i < j:
                for k in range(i, j):
                    source, start, size, mask = runs[k]
                    runs[k] = source, start, size, mask & (bit - 1)
                edges[i + 1:j + 1] = [a] * (j - i)
            delta = len(patch) - (b - a)
            if delta:
                edges[j + 1:] = [p + delta for p in edges[j + 1:]]
            if patch:
                runs.insert(j, (patch, 0, len(patch), future))
                edges.insert(j + 1, a + len(patch))

        # Every live run initially belongs to all future reads. Clear
        # just this read's excluded prefix and suffix.
        if lo:
            for k in range(_cut(runs, edges, lo)):
                source, start, size, mask = runs[k]
                runs[k] = source, start, size, mask & ~bit
        if hi < edges[-1]:
            for k in range(_cut(runs, edges, hi), len(runs)):
                source, start, size, mask = runs[k]
                runs[k] = source, start, size, mask & ~bit
        future ^= bit
        bit <<= 1
    return runs


def _group(parts, group, join):
    # Ignore pieces absent from all four reads. Consecutive pieces
    # present in all four can be joined once before splitting into pairs.
    local = []
    common = None
    for mask, part in parts:
        take = mask & group
        if take == group:
            common = part if common is None else join(common, part)
        elif take:
            if common is not None:
                local.append((group, common))
                common = None
            local.append((take, part))
    if common is not None:
        local.append((group, common))
    return local


def _batch(data, jobs, scan, join, empty):
    parts = [(mask, scan(source[start:start + size]))
             for source, start, size, mask in _plan(data, jobs) if mask]
    # Adjacent requests tend to have long identical interiors. Accumulate
    # a stretch selected by both once, even when their prefixes differ.
    replies = []
    for i in range(0, len(jobs), 2):
        if i % 4 == 0:
            local = _group(parts, 15 << i, join) if i + 4 <= len(jobs) else parts
        one = 1 << i
        both = 3 << i
        left = right = shared = None
        for mask, part in local:
            take = mask & both
            if take == both:
                shared = part if shared is None else join(shared, part)
            elif take:
                if shared is not None:
                    left = shared if left is None else join(left, shared)
                    right = shared if right is None else join(right, shared)
                    shared = None
                if take == one:
                    left = part if left is None else join(left, part)
                else:
                    right = part if right is None else join(right, part)
        if shared is not None:
            left = shared if left is None else join(left, shared)
            right = shared if right is None else join(right, shared)
        replies.append(empty if left is None else left)
        if i + 1 < len(jobs):
            replies.append(empty if right is None else right)
    return tuple(replies)


def optimized(payload):
    data, jobs, ops = _unpack(payload)
    if not _worth_partitioning(jobs):
        return _plain(data, jobs, ops[0])
    return _batch(data, jobs, *ops)


def label():
    return (
        "Recompute visitor flow and peak growth after gate log corrections",
        "Preview selection widths across multiline document revisions",
        "Track the largest vibration impulse as suspect samples are repaired",
        "Count rejects in separate production lots from newest to oldest",
    )


def _traffic(draw, count):
    # Signed changes in occupancy. Opening and closing periods have a drift.
    return tuple(int(draw() * 9) - 4 + (i % 360 < 80) - (i % 360 >= 280)
                 for i in range(count))


def cases(seed):
    draw = Random(seed).random

    flow = _traffic(draw, 9216)
    changes = []
    n = len(flow)
    for removed, added in ((0, 0), (8, 3), (0, 17), (5, 4),
                           (12, 0), (7, 7), (2, 5), (5, 9)):
        fixes = []
        if removed or added:
            start = int((0.12 + 0.74 * draw()) * n)
            fixes.append((start, start + removed, _traffic(draw, added)))
            n += added - removed
            for _ in range(4):
                j = int(draw() * (n - 3))
                fixes.append((j, j + 3, _traffic(draw, 3)))
        changes.append((tuple(fixes), int(draw() * n / 9), n - int(draw() * n / 9)))

    # A proof of a departure board. Each revision changes several lines.
    stops = (b"Market Street", b"Museum via South Bank", b"North Terminal",
             b"Park and Ride via Stadium", b"Old Town via Library")
    notes = (b"", b"  Limited stops.", b"  Transfer at the main entrance.",
             b"  Change here for the next service to the outer loop.")

    def line():
        clock = int(draw() * 24), int(draw() * 60), 1 + int(draw() * 18)
        return (b"%02d:%02d   Bay %02d   " % clock + stops[int(draw() * len(stops))]
                + notes[int(draw() * len(notes))] + b"\n")

    proof = b"".join(line() for _ in range(1500))
    revisions = [((), 1100, len(proof) - 2100)]
    draft = bytearray(proof)
    for batch in range(7):
        edits = []
        for k in range(5):
            pos = int(draw() * len(draft))
            a = draft.rfind(b"\n", 0, pos) + 1
            b = draft.find(b"\n", pos) + 1
            patch = line()
            if k == 0:
                patch = b"" if batch % 2 else patch + b"  Temporary stop on the east side.\n"
            edits.append((a, b, patch))
            draft[a:b] = patch
        n = len(draft)
        revisions.append((tuple(edits), int(draw() * n / 8), n - int(draw() * n / 8)))

    # Already flagged vibration sensor impulses, in repair priority order.
    samples = [int(draw() * 24001) - 12000 for _ in range(12288)]
    repairs = [((), 512, len(samples) - 512)]
    for i in range(7):
        edits = []
        for k in range(5):
            sector = (13 * (5 * i + k)) % 35
            j = 1024 + 290 * sector + int(draw() * 275)
            size = 30500 - 2100 * i + int(draw() * 500)
            samples[j] = size if k % 2 else -size
            estimate = (samples[j - 1] + samples[j + 1]) // 2
            edits.append((j, j + 1, (estimate,)))
        repairs.append((tuple(edits), int(draw() * 920), len(samples) - int(draw() * 920)))

    # Zero means passed. Nonzero codes identify different reject reasons.
    lots = bytes(max(0, int(draw() * 50) - 46) for _ in range(8192))
    audits = tuple(((), j + int(draw() * 10), j + 1024 - int(draw() * 10))
                   for j in range(7168, -1, -1024))
    return {
        "first": ("flow", flow, tuple(changes)),
        "second": ("lines", proof, tuple(revisions)),
        "third": ("peak", tuple(samples), tuple(repairs)),
        "adverse": ("rejects", lots, audits),
    }
