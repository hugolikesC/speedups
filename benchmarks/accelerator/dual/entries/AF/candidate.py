"""Interleave short observations of both stages with direct or selective runs."""


def _observe(tables, key, pos):
    # The stored index belongs to an earlier complete answer or this miss.
    kind = type(key)
    if kind is int or kind is str or kind is bytes:
        return tables[kind].setdefault(key, pos)
    return pos


def _reserve(tables):
    # The next observation and its continuation can insert at most 256 keys.
    if sum(map(len, tables.values())) > 4096 - 256:
        for table in tables.values():
            table.clear()


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    sources = {int: {}, str: {}, bytes: {}}
    prepared = {int: {}, str: {}, bytes: {}}
    out = []
    emit = out.append
    gap = 64
    tail = n - 48 if n >= 256 else n
    start = 0
    try:
        while start < n:
            if start > 4096 - 256:
                _reserve(sources)
                _reserve(prepared)
            first = second = None
            hits = 0
            split = min(n, start + 16)
            for i in range(start, split):
                x = items[i]
                j = _observe(sources, x, i)
                if j < i:
                    first = type(x)
                    hits += 1
                    emit(out[j])
                    continue
                y = prepare(x)
                j = _observe(prepared, y, i)
                if j < i:
                    second = type(y)
                    hits += 1
                    emit(out[j])
                else:
                    emit(finish(y))

            # Force one full observation inside the final 64 on long jobs.
            span = gap if not hits else (240 if hits > 1 else 48)
            end = min(tail if split < tail else n, split + span)
            if not hits:
                out.extend(map(finish, map(prepare, items[split:end])))
                if len(out) != end:
                    raise RuntimeError("callback raised StopIteration")
                gap = min(384, 2 * gap)
            else:
                gap = 64
                reuse = prepared[second].setdefault if second is not None else None
                if first is None:
                    # Unique sources need no lookups in this continuation.
                    for i in range(split, end):
                        y = prepare(items[i])
                        j = reuse(y, i) if type(y) is second else i
                        emit(out[j] if j < i else finish(y))
                else:
                    lookup = sources[first].setdefault
                    for i in range(split, end):
                        x = items[i]
                        if type(x) is first:
                            j = lookup(x, i)
                            if j < i:
                                emit(out[j])
                                continue
                        y = prepare(x)
                        if second is not None and type(y) is second:
                            j = reuse(y, i)
                            if j < i:
                                emit(out[j])
                                continue
                        emit(finish(y))
            start = end
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
