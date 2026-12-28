"""Pay for a partial index with work on queries it could not yet answer."""

from collections import defaultdict
from itertools import accumulate


# One byte has 256 values. Also use this as a small allocation cutoff.
_BLOCK = 256


def _slots(count, default):
    if count <= _BLOCK:
        return [default] * count
    return defaultdict(type(default))


def _totals(versions, requests):
    full = _slots(len(versions), None)
    credit = _slots(len(versions), 0)
    windows = {}
    answers = []
    append = answers.append
    for key, start, stop in requests:
        prefix = full[key]
        if prefix is not None:
            append(prefix[stop] - prefix[start])
            continue

        width = stop - start
        if not width:
            append(0)
            continue
        data = versions[key]
        n = len(data)
        size = credit[key]
        if size >= _BLOCK:
            window = windows.get(key)
            if window is not None:
                lo, hi, prefix = window
                if lo <= start and stop <= hi:
                    append(prefix[stop - lo] - prefix[start - lo])
                    continue
            if width <= size < n and (window is None or size >= 2 * (hi - lo)):
                # Pad both ends, shifting the padding inward at a boundary.
                lo = max(0, min(start - (size - width) // 2, n - size))
                hi = lo + size
                prefix = list(accumulate(data[lo:hi], initial=0))
                windows[key] = lo, hi, prefix
                append(prefix[stop - lo] - prefix[start - lo])
                continue

        if size >= n:
            windows.pop(key, None)
            prefix = full[key] = list(accumulate(data, initial=0))
            append(prefix[stop] - prefix[start])
        else:
            credit[key] = size + 2 * width
            append(sum(data[start:stop]))
    return tuple(answers)


def _occurrences(versions, requests):
    full = _slots(len(versions), None)
    credit = _slots(len(versions), 0)
    suffixes = {}
    answers = []
    append = answers.append
    for key, start, code in requests:
        last = full[key]
        if last is not None:
            append(last(code, -1) >= start)
            continue

        data = versions[key]
        n = len(data)
        width = n - start
        if not width:
            append(False)
            continue
        size = credit[key]
        if size >= _BLOCK:
            suffix = suffixes.get(key)
            if suffix is not None:
                length, last = suffix
                if width <= length:
                    append(last(code, -1) >= start)
                    continue
            if width <= size < n and (suffix is None or size >= 2 * length):
                lo = n - size
                last = dict(zip(data[lo:], range(lo, n))).get
                suffixes[key] = size, last
                append(last(code, -1) >= start)
                continue

        if size >= n:
            suffixes.pop(key, None)
            last = full[key] = dict(zip(data, range(n))).get
            append(last(code, -1) >= start)
            continue

        if width < _BLOCK:
            # Charge the short slice width, including on early hits.
            append(code in data[start:])
        else:
            # No large suffix copy. Credit just the comparisons made.
            try:
                offset = data.index(code, start)
            except ValueError:
                append(False)
            else:
                width = offset - start + 1
                append(True)
        credit[key] = size + 2 * width
    return tuple(answers)


def _digits(data):
    """Two base-16 digits, with shared rows once a power stops changing."""
    n = len(data)
    compact = n <= _BLOCK
    identity = bytes(range(n)) if compact else range(n)
    stride = bytes(data) if compact else data
    tables = []
    for length in (17, 16):
        rows = [identity, stride]
        if compact:
            key = stride.ljust(_BLOCK, b"\0")
        row = stride
        for _ in range(2, length):
            after = row.translate(key) if compact else [stride[x] for x in row]
            if after == row:
                rows.extend([row] * (length - len(rows)))
                break
            rows.append(after)
            row = after
        if length == 17:
            # The extra sixteenth jump becomes digit one's stride.
            stride = rows.pop()
        tables.append(rows)
    return tables


def _walks(versions, requests):
    full = _slots(len(versions), None)
    spent = _slots(len(versions), 0)
    paths = {}
    answers = []
    append = answers.append
    for key, vertex, steps in requests:
        if not steps:
            append(vertex)
            continue
        table = full[key]
        if table is None:
            data = versions[key]
            n = len(data)
            cost = spent[key]
            if n <= _BLOCK:
                # Byte translation composes all vertices in one operation.
                build = cost >= (_BLOCK + n) // 2
            else:
                cache = paths.get(key)
                if cache is None:
                    cache = paths[key] = {}
                entry = cache.get(vertex, 0)
                if type(entry) is list:
                    append(entry[steps])
                    continue
                build = cost >= 30 * n

            first = data[vertex]
            if steps == 1 or first == vertex:
                append(first)
                continue
            if not build:
                if n > _BLOCK:
                    if entry + steps >= _BLOCK:
                        row = [vertex, first]
                        cache[vertex] = row
                        vertex = first
                        for _ in range(_BLOCK - 2):
                            vertex = data[vertex]
                            row.append(vertex)
                        spent[key] = cost + _BLOCK - 1
                        append(row[steps])
                        continue
                    cache[vertex] = entry + steps

                spent[key] = cost + steps
                vertex = first
                for _ in range(steps - 1):
                    vertex = data[vertex]
                append(vertex)
                continue
            paths.pop(key, None)
            table = full[key] = _digits(data)
        low, high = table
        append(high[steps >> 4][low[steps & 15][vertex]])
    return tuple(answers)


def improved(payload):
    kind, versions, requests = payload
    if kind == "sum":
        return _totals(versions, requests)
    if kind == "recent":
        return _occurrences(versions, requests)
    if kind == "walk":
        return _walks(versions, requests)
    raise ValueError(kind)
