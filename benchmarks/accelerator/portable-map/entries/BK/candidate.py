"""A bounded first-batch map with deferred admission of distinct pages."""


def _apply(function, keys):
    result = tuple(map(function, keys))
    if len(result) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return result


def _page(function, block, saved, deferred):
    if deferred:
        # A distinct page already produced ordered answers. Index them
        # only when this page actually shares a key with it.
        if saved.keys().isdisjoint(block):
            saved.clear()
        else:
            saved.update(zip(saved, deferred))

    if saved:
        try:
            return tuple(map(saved.__getitem__, block)), saved, ()
        except KeyError:
            pass  # Only lookups ran. No callback is retried.
        if len(saved) + len(block) > 4096:
            retained = {x: saved[x] for x in block if x in saved}
            saved.clear()
            saved = retained

    order = dict.fromkeys(block)
    needed = tuple(x for x in order if x not in saved) if saved else order
    values = _apply(function, needed)
    if len(needed) == len(block):
        return values, order, values
    saved.update(zip(needed, values))
    return tuple(map(saved.__getitem__, block)), saved, ()


def run(function, items):
    n = len(items)
    if n < 16:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not str and kind is not int:
        return _apply(function, items)
    for item in items:
        if type(item) is not kind:
            return _apply(function, items)

    if items[0] == items[-1] and items.count(items[0]) == n:
        return _apply(function, items[:1]) * n
    if n <= 4096:
        return _page(function, items, {}, ())[0]

    output = []
    saved = {}
    deferred = ()
    previous = ()
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if block != previous:
            values, saved, deferred = _page(function, block, saved, deferred)
            previous = block
        output.extend(values)
    return tuple(output)
