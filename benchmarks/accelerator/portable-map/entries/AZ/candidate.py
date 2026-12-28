"""First-batch mapping with bounded reuse that can switch on and off."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    size = len(items)
    if size < 32:
        return _direct(function, items)

    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    if size <= 1024 or items[0] == items[-1]:
        copies = items.count(items[-1])
        if copies == size:
            return _direct(function, items[:1]) * size
        if size <= 1024:
            if copies == 1:
                return _direct(function, items)
            # One block fits in a single insertion-ordered table.
            values = dict.fromkeys(items)
            answers = _direct(function, values)
            values.update(zip(values, answers))
            return tuple(map(values.__getitem__, items))

    # Wrap a local function so the cache never needs metadata from the caller.
    def evaluate(key):
        return function(key)

    cached = None
    active = False
    result = []
    for start in range(0, size, 1024):
        block = items[start:start + 1024]
        if not active and block.count(block[-1]) > 1:
            if cached is None:
                from functools import lru_cache
                cached = lru_cache(maxsize=4096)(evaluate)
            active = True
            hits = 0

        result.extend(map(cached if active else function, block))
        if len(result) != start + len(block):
            raise RuntimeError("callback raised StopIteration")

        if active:
            total = cached.cache_info().hits
            if 4 * (total - hits) < len(block):
                cached.cache_clear()
                active = False
            hits = total
    return tuple(result)
