"""Materialize reusable answer values directly from immutable columns."""

from collections import defaultdict
from itertools import islice


def _lines(source, requests):
    # End each native split at a complete line. Even the empty source has a line.
    lines = []
    out = []
    start, size = 0, len(source)
    for rank in requests:
        while rank >= len(lines) and start <= size:
            end = source.find(10, start + 1024)
            if end < 0:
                lines.extend(source[start:].split(b"\n"))
                start = size + 1
            else:
                lines.extend(source[start:end].split(b"\n"))
                start = end + 1
        out.append(lines[rank] if rank < len(lines) else None)
    return tuple(out)


def _gaps(source, ticks, requests):
    # The byte domain permits direct addressing. Keep ticks at ordinal indices.
    buckets = [None] * 256
    starts = [0] * 256
    find = source.find
    out = []
    for code, lo, hi in requests:
        values = buckets[code]
        if values is None:
            values = buckets[code] = []
        if hi >= len(values):
            start = starts[code]
            if start >= 0:
                for _ in range(len(values), hi + 1):
                    pos = find(code, start)
                    if pos < 0:
                        start = -1
                        break
                    values.append(ticks[pos])
                    start = pos + 1
                starts[code] = start
            if hi >= len(values):
                out.append(None)
                continue
        out.append(values[hi] - values[lo])
    return tuple(out)


def _pages(labels, records, requests):
    # Group a shared prefix of the input for all clients. Native lookahead can
    # prove a queue is exhausted without grouping the entire remaining suffix.
    pairs = zip(labels, records)
    groups = defaultdict(list)
    get = groups.get
    exhausted = set()
    frontier, size = 0, len(labels)
    out = []
    for name, offset, count in requests:
        if count is None:
            if frontier < size:
                for key, row in pairs:
                    groups[key].append(row)
                frontier = size
            rows = get(name, ())
            out.append(tuple(rows) if offset == 0 else tuple(rows[offset:]))
            continue
        if count == 0:
            out.append(())
            continue
        stop = offset + count
        rows = get(name, ())
        while frontier < size and len(rows) < stop and name not in exhausted:
            try:
                found = labels.index(name, frontier)
            except ValueError:
                exhausted.add(name)
                if len(exhausted) < 3:
                    break
                end = size  # cap fruitless searches, then drain once
            else:
                end = min(size, found + 128)
            for key, row in islice(pairs, end - frontier):
                groups[key].append(row)
            frontier = end
            rows = get(name, ())
        out.append(tuple(rows[offset:stop]))
    return tuple(out)


def competitor(payload):
    operation, column, data, requests = payload
    if operation == "line":
        return _lines(column, requests)
    if operation == "gap":
        return _gaps(column, data, requests)
    if operation == "page":
        return _pages(column, data, requests)
    raise ValueError("unknown operation")
