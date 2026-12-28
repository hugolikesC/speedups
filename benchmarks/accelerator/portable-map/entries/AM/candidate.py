"""Use a bounded lookup only in regions with evidence of repeated work."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _reuse(function, block, memo):
    if memo:
        try:
            return tuple(map(memo.__getitem__, block))
        except KeyError:
            pass
    keys = dict.fromkeys(block)
    fresh = tuple(x for x in keys if x not in memo) if memo else keys
    if 8 * len(fresh) > 7 * len(block):
        # Keep the old table across a mostly unrelated interruption.
        return _direct(function, block)
    if len(memo) + len(fresh) > 3072:
        memo.clear()
        fresh = keys
    memo.update(zip(fresh, _direct(function, fresh)))
    if len(keys) == 1:
        return (memo[block[0]],) * len(block)
    return tuple(map(memo.__getitem__, block))


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for actual in map(type, items):
        if actual is not kind:
            return _direct(function, items)

    if items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    width = 1024
    out = []
    memo = {}
    for start in range(0, n, width):
        end = min(n, start + width)
        copy = (start >= width and end - start == width
                and items[start] == items[start - width]
                and items[start:end] == items[start - width:start])
        if not copy:
            # Adjacent pairs catch local runs as well as widely repeated keys.
            probe = items[start:end:16] + items[start + 1:end:16]
            if len(set(probe)) == len(probe) and (not memo or memo.keys().isdisjoint(probe)):
                continue
            if end == n and start == 0:
                return _reuse(function, items, memo)
        # Earlier direct spans must finish before any callbacks in this block.
        for pos in range(len(out), start, width):
            out.extend(_direct(function, items[pos:pos + width]))
        if copy:
            out.extend(out[-width:])
        else:
            out.extend(_reuse(function, items[start:end], memo))
    if not out:
        return _direct(function, items)
    for pos in range(len(out), n, width):
        out.extend(_direct(function, items[pos:pos + width]))
    return tuple(out)
