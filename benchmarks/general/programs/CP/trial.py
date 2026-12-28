"""On-demand occurrence positions for line reads, event gaps and queue pages."""

from collections import defaultdict
from random import Random


def label():
    return ("Read selected lines from an LF-delimited log",
            "Measure elapsed ticks between two occurrences of a sensor event",
            "Page through waiting jobs for selected queues in arrival order",
            "Export every queue once from a small busy scheduler")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # A viewer reopens records near the start of a longer diagnostic log.
    log = b"\n".join(b"unit=%02d sample=%05d" % (pick(64), pick(10000))
                     for _ in range(3000 + pick(400)))
    lines = tuple(pick(48) for _ in range(88))

    # A test bench records short bursts of common signals and two late markers.
    n = 6144 + pick(512)
    signals = bytearray(pick(16) for _ in range(n))
    signals[n - 400 + pick(100)] = 80
    signals[n - 100 + pick(100)] = 80
    ticks = []
    tick = 0
    for _ in range(n):
        tick += 1 + pick(7)
        ticks.append(tick)
    spans = []
    for i in range(96):
        if i % 13 == 0:
            spans.append((80, 0, 1))
        else:
            lo = pick(24)
            spans.append((pick(4), lo, lo + 1 + pick(12)))

    # The queue-name column and job records are stored separately at source.
    names = tuple("lane-" + str(i) for i in range(64))
    m = 4096 + pick(512)
    lanes = tuple(names[pick(8 if i < 256 else 64)] for i in range(m))
    records = tuple((i, pick(6), 1 + pick(100)) for i in range(m))
    pages = tuple(("overnight", 0, 1) if i % 12 == 0 else
                  (names[pick(8)], pick(10), 1 + pick(5)) for i in range(96))

    small = 768 + pick(128)
    busy = tuple(names[pick(32)] for _ in range(small))
    export = tuple((name, 0, None) for name in names[:32])
    return {"first": ("line", log, None, lines),
            "second": ("gap", bytes(signals), tuple(ticks), tuple(spans)),
            "third": ("page", lanes, records, pages),
            "adverse": ("page", busy, records[:small], export)}


def direct(payload):
    """Seek independently for each request without constructing an index."""
    op, column, data, requests = payload
    out = []
    if op == "line":
        find = column.find
        for rank in requests:
            start = 0
            for _ in range(rank):
                at = find(10, start)
                if at < 0:
                    out.append(None)
                    break
                start = at + 1
            else:
                end = find(10, start)
                out.append(column[start:] if end < 0 else column[start:end])
    elif op == "gap":
        find = column.find
        for code, lo, hi in requests:
            at = -1
            for j in range(hi + 1):
                at = find(code, at + 1)
                if at < 0:
                    out.append(None)
                    break
                if j == lo:
                    first = at
            else:
                out.append(data[at] - data[first])
    else:
        seek = column.index
        for name, offset, count in requests:
            found = []
            if count != 0:
                at = -1
                try:
                    for _ in range(offset):
                        at = seek(name, at + 1)
                    for _ in range(len(column) if count is None else count):
                        at = seek(name, at + 1)
                        found.append(data[at])
                except ValueError:
                    pass
            out.append(tuple(found))
    return tuple(out)


def strong(payload):
    """Use native line splitting or a single pass grouping actual values."""
    op, column, data, requests = payload
    if op == "line":
        lines = column.split(b"\n")
        n = len(lines)
        return tuple(lines[i] if i < n else None for i in requests)
    if op == "gap":
        by_code = [[] for _ in range(256)]
        for code, tick in zip(column, data):
            by_code[code].append(tick)
        return tuple(by_code[c][hi] - by_code[c][lo] if hi < len(by_code[c]) else None
                     for c, lo, hi in requests)
    groups = defaultdict(list)
    for name, row in zip(column, data):
        groups[name].append(row)
    get = groups.get
    return tuple(tuple(get(name, ())[offset:None if count is None else offset + count])
                 for name, offset, count in requests)


def _prefix(column):
    """Use per-label cursors until their scans cover four column lengths."""
    seek = column.find if type(column) is bytes else column.index
    n = len(column)
    states = {}
    budget = 4 * n
    full = None

    def through(value, need):
        nonlocal budget, full
        if full is not None:
            return full.get(value, ())
        state = states.get(value)
        if state is None:
            hits, start = [], 0
        else:
            hits, start = state
        if start < n and len(hits) < need:
            # Defer the rebuild until another search would actually be needed.
            if budget <= 0:
                states.clear()
                full = defaultdict(list)
                for i, label in enumerate(column):
                    full[label].append(i)
                return full.get(value, ())
            previous = start
            try:
                while len(hits) < need:
                    at = seek(value, start)
                    if at < 0:
                        start = n
                        break
                    hits.append(at)
                    start = at + 1
            except ValueError:  # tuple.index on an exhausted suffix
                start = n
            budget -= start - previous
            states[value] = hits, start
        return hits

    return through


def optimized(payload):
    """Discover only the requested prefixes of each label's occurrence list."""
    op, column, data, requests = payload
    through = _prefix(column)
    out = []
    if op == "line":
        for i in requests:
            ends = through(10, i + 1)
            if i > len(ends):
                out.append(None)
            else:
                start = ends[i - 1] + 1 if i else 0
                end = ends[i] if i < len(ends) else len(column)
                out.append(column[start:end])
    elif op == "gap":
        for code, lo, hi in requests:
            hits = through(code, hi + 1)
            out.append(data[hits[hi]] - data[hits[lo]] if hi < len(hits) else None)
    else:
        for name, offset, count in requests:
            if count == 0:
                out.append(())
                continue
            stop = len(column) if count is None else offset + count
            hits = through(name, stop)
            out.append(tuple(data[i] for i in hits[offset:stop]))
    return tuple(out)
