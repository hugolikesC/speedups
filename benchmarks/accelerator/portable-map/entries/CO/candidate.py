"""Exact type gating and bounded reuse for one pure map."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, items, saved):
    n = len(items)
    first = items[0]
    if first == items[-1] and items.count(first) == n:
        if saved is None:
            return (function(first),) * n
        if first not in saved:
            if len(saved) == 4096:
                saved.clear()
            saved[first] = function(first)
        return (saved[first],) * n

    overlap = saved and (first in saved or items[n // 2] in saved or items[-1] in saved)
    if overlap:
        try:
            return tuple(map(saved.__getitem__, items))
        except KeyError:
            pass
    elif n >= 256:
        # Three adjacent positions can reveal pairs starting on either parity.
        step = n // 64
        sample = items[::step] + items[1::step] + items[2::step]
        if len(set(sample)) == len(sample):
            return _direct(function, items)

    if saved and len(saved) + n > 4096:
        saved.clear()
    keys = dict.fromkeys(items)
    if len(keys) == n and not saved:
        return _direct(function, items)
    if saved is None:
        for key in keys:
            keys[key] = function(key)
        return tuple(map(keys.__getitem__, items))
    for key in keys:
        if key not in saved:
            saved[key] = function(key)
    return tuple(map(saved.__getitem__, items))


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not bytes and kind is not str:
        return _direct(function, items)

    from itertools import chain, repeat
    from operator import is_

    if not all(map(is_, repeat(kind), map(type, items))):
        return _direct(function, items)

    try:
        if n <= 4096:
            return _block(function, items, None)
        saved = {}
        blocks = (_block(function, items[i:i + 2048], saved)
                  for i in range(0, n, 2048))
        return tuple(chain.from_iterable(blocks))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
