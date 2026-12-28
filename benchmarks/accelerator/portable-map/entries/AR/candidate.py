"""Bounded, order-preserving reuse for a single immutable batch."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    # map treats a callback's StopIteration as exhaustion.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _page(function, block, known):
    if known:
        try:
            return tuple(map(known.__getitem__, block))
        except KeyError:
            pass
        # Reserve space before collecting even one new key.
        if len(known) + len(block) > 4096:
            known.clear()

    if known:
        from itertools import filterfalse
        missing = dict.fromkeys(filterfalse(known.__contains__, block))
    else:
        missing = dict.fromkeys(block)

    if len(missing) == len(block):
        known.clear()
        return _apply(function, block)
    values = _apply(function, missing)
    known.update(zip(missing, values))
    return tuple(map(known.__getitem__, block))


def _pages(function, items):
    known = {}
    previous = ()
    for start in range(0, len(items), 2048):
        block = items[start:start + 2048]
        if block != previous:
            reply = _page(function, block, known)
            previous = block
        yield reply


def run(function, items):
    n = len(items)
    if not n:
        return ()
    if n >= 32:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            from itertools import chain, repeat
            from operator import is_

            if all(map(is_, map(type, items), repeat(kind))):
                if items[0] == items[-1] and items.count(items[0]) == n:
                    return _apply(function, items[:1]) * n
                if n <= 4096:
                    return _page(function, items, {})
                return tuple(chain.from_iterable(_pages(function, items)))
    return _apply(function, items)
