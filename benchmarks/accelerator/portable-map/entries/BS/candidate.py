"""Direct map with a checked type gate and local decisions for each region."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _uniform(block):
    x = block[0]
    n = len(block)
    return x == block[-1] == block[n // 2] and block.count(x) == n


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _direct(function, items)
    if type(items[-1]) is not kind or type(items[n // 2]) is not kind:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    if _uniform(items):
        return _direct(function, items[:1]) * n

    cached = None
    output = []
    for start in range(0, n, 256):
        block = items[start:start + 256]
        size = len(block)
        if n > 256 and _uniform(block):
            if start and block[0] == items[start - 1]:
                value = output[-1]
            else:
                fn = function if cached is None else cached
                value = _direct(fn, block[:1])[0]
            output.extend((value,) * size)
            continue

        fn = function
        if size >= 32:
            mid = size // 2
            sample = block[:8] + block[mid - 4:mid + 4] + block[-8:]
            if len(set(sample)) <= 21:
                if cached is None:
                    from functools import lru_cache
                    cached = lru_cache(4096)(lambda key: function(key))
                fn = cached
        if n <= 256:
            return _direct(fn, block)
        output.extend(map(fn, block))
        if len(output) != start + size:
            raise RuntimeError("callback raised StopIteration")
    return tuple(output)
