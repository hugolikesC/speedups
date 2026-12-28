"""Defer indexing until a block shows local or adjacent reuse."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _eligible(items):
    kind = type(items[0])
    if kind is not int and kind is not bytes and kind is not str:
        return False
    for x in items:
        if type(x) is not kind:
            return False
    return True


def _flush(out, function, items, end):
    for i in range(len(out), end, 2048):
        out.extend(_apply(function, items[i:min(i + 2048, end)]))


def run(function, items):
    n = len(items)
    if n < 64 or not _eligible(items):
        return _apply(function, items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return _apply(function, items[:1]) * n

    out, memo = [], {}
    start, width, hot = 0, 256, False
    prior, previous = None, 0
    while start < n:
        end = min(start + width, n)
        hit = hot and items[start] in memo
        linked, seen = False, None
        if hit:
            use = True
        else:
            cut = min(start + 12, end)
            probe = items[start:cut] + items[cut:end:max(1, (end - cut) // 24)]
            seen = set(probe)
            linked = prior is not None and len(seen & prior) >= 4
            use = (linked or len(probe) - len(seen) >= 2
                   or (len(memo) >= 3 and len(seen & memo.keys()) >= 3))
        if use:
            _flush(out, function, items, start)
            if linked:
                memo = dict(zip(items[previous:start], out[previous:start]))
            block = items[start:end]
            if memo and block[0] in memo:
                try:
                    out.extend(map(memo.__getitem__, block))
                except KeyError:
                    block = block[len(out) - start:]
                else:
                    block = ()
            if block:
                keys = dict.fromkeys(block)
                missing = [x for x in keys if x not in memo] if memo else keys
                use = 4 * len(missing) <= 3 * len(block)
                if use:
                    if len(memo) + len(missing) > 2048:
                        memo = {x: memo[x] for x in keys if x in memo}
                    memo.update(zip(missing, _apply(function, missing)))
                    out.extend(map(memo.__getitem__, block))
        prior, previous = (None if use else seen), start
        width = min(1024, 2 * width) if use == hot else 256
        start, hot = end, use

    if not out:
        return _apply(function, items)
    _flush(out, function, items, n)
    return tuple(out)
