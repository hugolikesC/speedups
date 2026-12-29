"""Keep a stage index only while real requests demonstrate reuse."""


def _kind(value):
    cls = type(value)
    if cls is int or cls is str or cls is bytes:
        return cls
    return None


def _block(prepare, finish, items, out, stop):
    base = len(out)
    append = out.append
    source = middle = None
    sources, prepared = {}, {}

    # Begin near twice the square root of the block length.
    start = base
    end = base + (1 << ((stop - base).bit_length() // 2 + 1))
    while start < stop:
        used_source = used_middle = False
        if source is None and start != base:
            if middle is None:
                out.extend(map(finish, map(prepare, items[start:stop])))
                return
            for pos, value in enumerate(map(prepare, items[start:end]), start):
                if type(value) is middle:
                    old = prepared.setdefault(value, pos)
                    if old != pos:
                        append(out[old])
                        used_middle = True
                        continue
                append(finish(value))
            if len(out) != end:
                raise RuntimeError("prepare raised StopIteration")
        else:
            for pos in range(start, end):
                item = items[pos]
                # The first eligible value in each stage selects its key type.
                if source is None:
                    source = _kind(item)
                if type(item) is source:
                    # Only an earlier position has an answer to copy.
                    old = sources.setdefault(item, pos)
                    if old != pos:
                        append(out[old])
                        used_source = True
                        continue
                value = prepare(item)
                if middle is None and start == base:
                    middle = _kind(value)
                if type(value) is middle:
                    old = prepared.setdefault(value, pos)
                    if old != pos:
                        append(out[old])
                        used_middle = True
                        continue
                append(finish(value))
        if not used_source:
            source = None
            sources.clear()
        if not used_middle:
            middle = None
            prepared.clear()
            value = None
        start, end = end, min(stop, base + 4 * (end - base))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != n:
            raise RuntimeError("callback raised StopIteration")
        return values
    result = []
    try:
        for start in range(0, n, 4096):
            stop = min(n, start + 4096)
            if stop - start < 32:
                result.extend(map(finish, map(prepare, items[start:stop])))
            else:
                _block(prepare, finish, items, result, stop)
            if len(result) != stop:
                raise RuntimeError("callback raised StopIteration")
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(result)
