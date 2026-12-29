"""Experimental two-stage map. No preparation or storage between calls."""

__all__ = ("map_stages",)


def _kind(x):
    t = type(x)
    return t if t is str or t is int or t is bytes else None


def _inputs(block, width):
    kind = _kind(block[0])
    if kind is None:
        return block
    sample = block[:width]
    for x in sample:
        if type(x) is not kind:
            return block
    if len(set(sample)) == len(sample):
        return block
    for x in block:
        if type(x) is not kind:
            return block
    return dict.fromkeys(block)


def _block(prepare, finish, block, done):
    width = (1 << ((len(block).bit_length() + 2) // 2)) + 1
    source = _inputs(block, width)
    pending = iter(source)
    kind = type(next(iter(done))) if done else None
    limit = len(done) + width
    find, miss = done.get, object()
    out = []
    for x in pending:
        key = prepare(x)
        if type(key) is not kind:
            if out:
                out.append(finish(key))
                continue
            done.clear()
            kind = _kind(key)
            if kind is None:
                out.append(finish(key))
                break
            limit = width
        value = find(key, miss)
        if value is miss:
            value = finish(key)
            if len(done) == 4096:
                done.clear()
            done[key] = value
            if len(done) == limit and len(out) + 1 == width:
                # A distinct prefix can hide later repeats. Skip only lookups.
                out.append(value)
                done.clear()
                break
        out.append(value)
    if len(out) < len(source):
        out.extend([finish(prepare(x)) for x in pending])
    if source is block:
        return tuple(out)
    if len(source) == 1:
        return (out[0],) * len(block)
    source.update(zip(source, out))
    return tuple(map(source.__getitem__, block))


def map_stages(prepare, finish, items):
    """Map two pure value functions over a plain tuple, in order.

    Return immutable values independent of object identity. Equal plain ints,
    strings or bytes of the same type may share work within this call.
    """
    if type(items) is not tuple:
        raise TypeError("items must be a plain tuple")
    if not callable(prepare) or not callable(finish):
        raise TypeError("expected two callables")
    n = len(items)
    try:
        if n < 3:
            if not n:
                return ()
            a = items[0]
            mid = prepare(a)
            first = finish(mid)
            if n == 1:
                return (first,)
            b = items[1]
            if type(b) is _kind(a) and b == a:
                return first, first
            other = prepare(b)
            if type(other) is _kind(mid) and other == mid:
                return first, first
            return first, finish(other)
        done = {}
        if n <= 4096:
            return _block(prepare, finish, items, done)
        out = []
        for start in range(0, n, 4096):
            out.extend(_block(prepare, finish, items[start:start+4096], done))
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
