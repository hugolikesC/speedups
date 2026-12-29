"""Select source and intermediate reuse independently from completed work."""


def _index(kind, tables):
    if kind is int:
        return tables[0].setdefault
    if kind is str:
        return tables[1].setdefault
    if kind is bytes:
        return tables[2].setdefault
    return None


def _reserve(tables, count):
    # At most one new entry per position, across all three types.
    if sum(map(len, tables)) + count > 4096:
        for table in tables:
            table.clear()


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    sources = ({}, {}, {})
    prepared = ({}, {}, {})
    source_type = value_type = None
    source_index = value_index = None
    out = []
    add = out.append
    start = 0
    try:
        while start < n:
            # Shorten the last windows to revisit late changes in traffic.
            left = n - start
            width = min(512, left // 2) if left >= 128 else left
            stop = start + width
            split = start + min(24, width // 8)
            if stop == n:
                # Keep the last short window fully indexed on long jobs.
                split = min(stop, max(split, start + n // 64))
            source_on = value_on = True
            for lo, hi in ((start, split), (split, stop)):
                if lo == hi:
                    continue
                if not (source_on or value_on):
                    out.extend(map(finish, map(prepare, items[lo:hi])))
                    if len(out) != hi:
                        raise RuntimeError("callback raised StopIteration")
                    continue

                if hi > 4096:
                    if source_on:
                        _reserve(sources, hi - lo)
                    if value_on:
                        _reserve(prepared, hi - lo)
                source_hits = value_hits = 0
                for i in range(lo, hi):
                    item = items[i]
                    if source_on:
                        kind = type(item)
                        if kind is not source_type:
                            source_type = kind
                            source_index = _index(kind, sources)
                        if source_index is not None:
                            first = source_index(item, i)
                            if first != i:
                                add(out[first])
                                source_hits += 1
                                continue

                    value = prepare(item)
                    if value_on:
                        kind = type(value)
                        if kind is not value_type:
                            value_type = kind
                            value_index = _index(kind, prepared)
                        if value_index is not None:
                            first = value_index(value, i)
                            if first != i:
                                add(out[first])
                                value_hits += 1
                                continue
                    add(finish(value))

                source_on = source_hits >= 2
                value_on = value_hits >= 2
            start = stop
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
