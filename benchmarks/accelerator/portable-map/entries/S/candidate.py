"""Reconsider reuse in each block and compact the lookup around current hits."""


def _direct(function, keys):
    result = tuple(map(function, keys))
    # map treats a callback's StopIteration as an early end of the input.
    if len(result) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return result


def _repeats(kind, chunk, middle):
    if kind is not int and max(len(chunk[0]), len(middle), len(chunk[-1])) > 256:
        # Test long text by equality without hashing a sample of whole strings.
        return chunk.count(middle) > 1 or chunk.count(chunk[0]) > 1
    probe = chunk[::((len(chunk) + 23) // 24)]
    return len(set(probe)) + 1 < len(probe)


def run(function, items):
    n = len(items)
    if n < 48:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    from itertools import filterfalse, repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    out, cache, chunk = [], {}, ()
    for start in range(0, n, 256):
        old, chunk = chunk, items[start:start + 256]
        size = len(chunk)
        if chunk == old:
            out.extend(out[-size:])
            continue
        if chunk[0] == chunk[-1] and chunk.count(chunk[0]) == size:
            key = chunk[0]
            if old and key == old[-1]:
                one = (out[-1],)
            elif cache and key in cache:
                one = (cache[key],)
            else:
                one = _direct(function, (key,))
            out.extend(one * size)
            continue
        if cache:
            try:
                hits = tuple(map(cache.__getitem__, chunk))
            except KeyError:
                pass
            else:
                out.extend(hits)
                continue

        middle = chunk[size // 2]
        shared = middle in old
        if not (shared or (cache and middle in cache) or _repeats(kind, chunk, middle)):
            if size == n:
                return _direct(function, chunk)
            cache.clear()
            out.extend(_direct(function, chunk))
            continue
        if shared and not cache:
            cache.update(zip(old, out[-len(old):]))
        distinct = dict.fromkeys(chunk)
        missing = tuple(filterfalse(cache.__contains__, distinct) if cache else distinct)
        if 4 * len(missing) > 3 * size:
            cache.clear()
            out.extend(_direct(function, chunk))
            continue
        if len(cache) + len(missing) > 3584:
            # Keep every current hit, leaving room for two blocks of keys.
            cache = {key: cache[key] for key in distinct if key in cache}
        cache.update(zip(missing, _direct(function, missing)))
        out.extend(map(cache.__getitem__, chunk))
    return tuple(out)
