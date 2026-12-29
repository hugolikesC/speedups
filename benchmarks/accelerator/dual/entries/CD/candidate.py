"""Two ordered stages with optional reuse of earlier output positions."""


def _position(key, i, tables, hits):
    kind = type(key)
    if kind is int or kind is str or kind is bytes:
        first = tables[kind].setdefault(key, i)
        if first != i:
            hits[kind] = hits.get(kind, 0) + 1
        return first
    return i


def _block(prepare, finish, block, out):
    size = len(block)
    if size < 64:
        out.extend(map(finish, map(prepare, block)))
        return

    sources = {int: {}, str: {}, bytes: {}}
    middles = {int: {}, str: {}, bytes: {}}
    source_hits, middle_hits = {}, {}
    take = 1 + (1 << ((size.bit_length() - 1) // 2))
    stream = iter(block)
    base = len(out)
    emit = out.append

    # Resolve real positions in order. If neither stage repeats, a second
    # short window can catch a change in the mix halfway through the block.
    for window in range(2):
        start = len(out)
        for i in range(start, start + take):
            x = next(stream)
            j = _position(x, i, sources, source_hits)
            if j == i:
                y = prepare(x)
                j = _position(y, i, middles, middle_hits)
                if j == i:
                    emit(finish(y))
                    continue
            emit(out[j])
        if source_hits or middle_hits:
            break
        if window or size < 256:
            out.extend(map(finish, map(prepare, stream)))
            return
        from itertools import islice
        middle = base + size // 2
        gap = islice(stream, middle - len(out))
        out.extend(map(finish, map(prepare, gap)))
        if len(out) != middle:
            raise RuntimeError("callback raised StopIteration")

    # Keep the most frequently reused exact type at each active stage.
    src = max(source_hits, key=source_hits.get, default=None)
    mid = max(middle_hits, key=middle_hits.get, default=None)
    if mid is not None:
        locate = middles[mid].setdefault

    if src is None:
        for i, y in enumerate(map(prepare, stream), len(out)):
            if type(y) is mid:
                j = locate(y, i)
                if j != i:
                    emit(out[j])
                    continue
            emit(finish(y))
        return

    find = sources[src].setdefault
    for i, x in enumerate(stream, len(out)):
        if type(x) is src:
            j = find(x, i)
            if j != i:
                emit(out[j])
                continue
        y = prepare(x)
        if mid is not None and type(y) is mid:
            j = locate(y, i)
            if j != i:
                emit(out[j])
                continue
        emit(finish(y))


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    try:
        for begin in range(0, n, 4096):
            end = min(n, begin + 4096)
            _block(prepare, finish, items[begin:end], out)
            # map treats a callback's StopIteration as exhaustion.
            if len(out) != end:
                raise RuntimeError("callback raised StopIteration")
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
