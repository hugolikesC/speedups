"""Ordered range summaries by undoing only the splits seen by earlier readers."""

from bisect import bisect_left
from itertools import accumulate


def _flow(data, lo, hi):
    part = data if lo == 0 and hi == len(data) else data[lo:hi]
    if hi - lo < 8:
        net = high = 0
        for change in part:
            net += change
            if net > high:
                high = net
        return net, high
    return sum(part), max(accumulate(part, initial=0))


def _text(data, lo, hi):
    first = data.find(10, lo, hi)
    if first < 0:
        n = hi - lo
        return 0, n, n, n
    if first == hi - 1:
        n = first - lo
        return 1, n, 0, n
    lines = data[lo:hi].split(b"\n")
    return len(lines) - 1, first - lo, len(lines[-1]), max(map(len, lines))


def _peak(data, lo, hi):
    if hi - lo < 2:
        return abs(data[lo]) if lo < hi else 0
    part = data if lo == 0 and hi == len(data) else data[lo:hi]
    return max(abs(max(part)), abs(min(part)))


def _rejects(data, lo, hi):
    return (hi - lo) - data.count(0, lo, hi)


def _plain(data, jobs, scan):
    """Use native range counting for bytes and make a private copy only on demand."""
    answers = []
    writable = False
    for edits, lo, hi in jobs:
        for start, end, patch in edits:
            if start == 0 and end == len(data):
                data, writable = patch, False
            elif start != end or patch:
                if not writable:
                    data = bytearray(data) if isinstance(data, bytes) else list(data)
                    writable = True
                data[start:end] = patch
        answers.append(scan(data, lo, hi))
    return tuple(answers)


def _strategy(data, jobs):
    # Every original or inserted position is a possible first visit. Any
    # volume beyond this bound must revisit existing positions.
    work = len(jobs)
    if work < 2 or work > 64:
        return "plain"
    excess = advance = retreat = 0
    spans = []
    fixed = True
    for edits, lo, hi in jobs:
        work += len(edits)
        if work > 256:
            return "plain"
        excess += hi - lo
        for a, b, patch in edits:
            size = len(patch)
            excess -= size
            drift = size - (b - a)
            if drift:
                fixed = False
                if drift > 0:
                    advance += drift
                else:
                    retreat -= drift
        # A surviving item's shift is a subset sum of the length changes.
        if lo < hi:
            spans.append((max(0, lo - advance), min(len(data), hi + retreat)))
    budget = work * (2048 if isinstance(data, bytes) else 128)
    if excess < budget:
        return "plain"
    right = covered = 0
    spans.sort()
    for lo, hi in spans:
        if hi > right:
            covered += max(0, hi - max(lo, right))
            right = hi
    if excess - covered < budget:
        return "plain"
    # Disconnected selections need not pay for the gaps between them.
    if fixed and covered == right - spans[0][0]:
        return "fixed"
    return "undo"


def _plan(data, jobs):
    """Slots name fragments. A split keeps the left ID and creates a right ID."""
    if data:
        edges, live = [0, len(data)], [0]
        leaves, used = [(data, 0, len(data))], [False]
    else:
        edges, live, leaves, used = [0], [], [], []
    views = []

    def cut(pos):
        i = bisect_left(edges, pos)
        if edges[i] != pos:
            left = live[i - 1]
            source, a, b = leaves[left]
            mid = a + pos - edges[i - 1]
            leaves[left] = source, a, mid
            right = len(leaves)
            leaves.append((source, mid, b))
            seen = used[left]
            used.append(seen)
            if seen:
                undo.append((left, right))
            live.insert(i, right)
            edges.insert(i, pos)
        return i

    for edits, lo, hi in jobs:
        undo = []
        for a, b, patch in edits:
            if a == b and not patch:
                continue
            i = cut(a)
            j = cut(b) if b != a else i
            delta = a + len(patch) - b
            if delta:
                edges[j + 1:] = [x + delta for x in edges[j + 1:]]
            if patch:
                live[i:j] = [len(leaves)]
                edges[i + 1:j + 1] = [a + len(patch)]
                leaves.append((patch, 0, len(patch)))
                used.append(False)
            else:
                del live[i:j]
                del edges[i + 1:j + 1]
        if lo < hi:
            i = cut(lo)
            j = cut(hi)
            view = live[i:j]
            for slot in view:
                used[slot] = True
        else:
            view = []
        views.append((view, undo))
    return leaves, used, views


def _fold(scan, items):
    if scan is _flow:
        net = high = 0
        for change, top in items:
            shifted = net + top
            if shifted > high:
                high = shifted
            net += change
        return net, high
    if scan is _text:
        count = head = tail = widest = 0
        for n, first, last, width in items:
            cross = tail + first
            if not count:
                head = cross
            if cross > widest:
                widest = cross
            if width > widest:
                widest = width
            tail = last if n else cross
            count += n
        return count, head, tail, widest
    return max(items, default=0) if scan is _peak else sum(items)


def _fixed(data, jobs, scan):
    """If edits preserve positions, partition once and overwrite summary slots."""
    cuts = set()
    for edits, lo, hi in jobs:
        cuts.add(lo)
        cuts.add(hi)
        for a, b, _ in edits:
            cuts.add(a)
            cuts.add(b)
    lo_min = min((lo for _, lo, hi in jobs if lo < hi), default=len(data))
    hi_max = max((hi for _, lo, hi in jobs if lo < hi), default=0)
    if lo_min >= hi_max:
        return (_fold(scan, ()),) * len(jobs)
    edges = sorted(x for x in cuts if lo_min <= x <= hi_max)
    rank = {x: i for i, x in enumerate(edges)}
    values = [scan(data, a, b) for a, b in zip(edges, edges[1:])]
    answers = []
    for edits, lo, hi in jobs:
        for a, b, patch in edits:
            if b <= lo_min or a >= hi_max:
                continue
            i, j = rank.get(a, 0), rank.get(b, len(values))
            if j == i + 1 and a >= lo_min and b <= hi_max:
                values[i] = scan(patch, 0, b - a)
            else:
                for k in range(i, j):
                    values[k] = scan(patch, edges[k] - a, edges[k + 1] - a)
        answers.append(_fold(scan, values[rank[lo]:rank[hi]] if lo < hi else ()))
    return tuple(answers)


def _shared(data, jobs, scan):
    leaves, used, views = _plan(data, jobs)
    values = [scan(src, a, b) if need else None
              for (src, a, b), need in zip(leaves, used)]
    answers = []
    get = values.__getitem__
    for ids, undo in reversed(views):
        answers.append(_fold(scan, map(get, ids)))
        # An earlier view retained the left ID for each of these whole blocks.
        for left, right in reversed(undo):
            x, y = values[left], values[right]
            if scan is _flow:
                top = x[0] + y[1]
                values[left] = x[0] + y[0], x[1] if x[1] > top else top
            elif scan is _text:
                n, head, tail, widest = x
                m, first, last, width = y
                values[left] = (n + m, head if n else head + first, last if m else tail + last,
                                max(widest, width, tail + first))
            elif scan is _peak:
                values[left] = max(x, y)
            else:
                values[left] = x + y
    answers.reverse()
    return tuple(answers)


def competitor(payload):
    tag, data, jobs = payload
    if jobs and len(jobs[0]) == 5:
        jobs = tuple((((a, b, patch),), lo, hi) for a, b, patch, lo, hi in jobs)
    if tag == "rejects":
        if not any(edits for edits, _, _ in jobs):
            return tuple((hi - lo) - data.count(0, lo, hi) for _, lo, hi in jobs)
        scan = _rejects
    elif tag == "flow":
        scan = _flow
    elif tag == "lines":
        scan = _text
    elif tag == "peak":
        scan = _peak
    else:
        raise ValueError(tag)
    strategy = _strategy(data, jobs)
    if strategy == "fixed":
        return _fixed(data, jobs, scan)
    if strategy == "undo":
        return _shared(data, jobs, scan)
    return _plain(data, jobs, scan)
