"""Choose direct or shared mapping separately for each region of one tuple."""


def _mapped(function, items):
    values = tuple(map(function, items))
    # map treats a callback's StopIteration as the end of its input.
    if len(values) != len(items):
        raise RuntimeError("mapping callback raised StopIteration")
    return values


def _repetitive(items, start):
    end = min(start + 2048, len(items))
    if end - start < 32:
        return False
    sample = (items[start:start + 16] + items[start + 16:end - 16:16]
              + items[end - 16:end])
    return 10 * len(set(sample)) <= 9 * len(sample)


def _blocks(function, shared, items, first):
    for start in range(0, len(items), 2048):
        reuse = start == first or (start > first and _repetitive(items, start))
        yield _mapped(shared if reuse else function, items[start:start + 2048])


def run(function, items):
    if len(items) < 64:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)

    from itertools import chain, repeat
    from operator import is_

    # Type identity avoids calling equality even on a hostile metaclass.
    if not all(map(is_, map(type, items), repeat(kind))):
        return _mapped(function, items)

    for start in range(0, len(items), 2048):
        if _repetitive(items, start):
            from functools import lru_cache

            # Wrap our own function so the decorator never inspects the callback.
            limit = None if len(items) <= 4096 else 4096
            shared = lru_cache(limit)(lambda value: function(value))
            if len(items) <= 2048:
                return _mapped(shared, items)
            return tuple(chain.from_iterable(_blocks(function, shared, items, start)))
    return _mapped(function, items)
