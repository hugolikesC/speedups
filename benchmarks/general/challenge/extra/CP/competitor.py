"""Materialize requested values directly, with storage-specific access paths."""

from collections import defaultdict


def _lines(text, requests):
    # End each block at an actual LF, even when one line exceeds the block.
    rows = []
    out = []
    start = available = 0
    for rank in requests:
        if rank < available:
            out.append(rows[rank])
            continue
        while rank >= available and start >= 0:
            end = text.find(10, start + 2048)
            if end < 0:
                rows.extend(text[start:].split(b"\n"))
                start = -1
            else:
                rows.extend(text[start:end].split(b"\n"))
                start = end + 1
            available = len(rows)
        out.append(rows[rank] if rank < available else None)
    return tuple(out)


def _gaps(events, ticks, requests):
    find = events.find
    n = len(events)
    times = [None] * 256
    cursor = [0] * 256
    out = []
    for code, lo, hi in requests:
        values = times[code]
        if values is None:
            values = times[code] = []
        if hi >= len(values):
            pos = cursor[code]
            if pos < n:
                for _ in range(hi + 1 - len(values)):
                    at = find(code, pos)
                    if at < 0:
                        pos = n
                        break
                    values.append(ticks[at])
                    pos = at + 1
                cursor[code] = pos
            if hi >= len(values):
                out.append(None)
                continue
        out.append(values[hi] - values[lo])
    return tuple(out)


def _group(labels, records):
    rows = defaultdict(list)
    for name, record in zip(labels, records):
        rows[name].append(record)
    return rows


def _pages(labels, records, requests):
    if not requests:
        return ()
    n = len(labels)
    # Group one short prefix for shallow requests shared by many queues.
    # An unbounded export instead starts with a single full grouping.
    head = n if requests[0][2] is None else min(128, n)
    groups = _group(labels[:head], records[:head])
    seek = labels.index
    cursors = {}
    budget = 2 * n
    out = []
    for name, offset, count in requests:
        if count == 0:
            out.append(())
            continue
        stop = n if count is None else offset + count
        rows = groups.get(name, ())
        if head < n and stop > len(rows):
            start = cursors.get(name, head)
            if start < n:
                if budget <= 0 or count is None:
                    groups = _group(labels, records)
                    head = n
                    cursors.clear()
                    rows = groups.get(name, ())
                else:
                    rows = groups[name]
                    pos = start
                    try:
                        for _ in range(stop - len(rows)):
                            at = seek(name, pos)
                            rows.append(records[at])
                            pos = at + 1
                    except ValueError:
                        pos = n
                    cursors[name] = pos
                    budget -= pos - start
        if offset == 0 and stop >= len(rows):
            out.append(tuple(rows))
        else:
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
    raise ValueError(operation)
