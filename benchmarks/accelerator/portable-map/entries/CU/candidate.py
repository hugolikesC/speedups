"""Choose direct or bounded memoized map using a sparse sample of offsets."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("map callback raised StopIteration")
    return result


def _repeats(items, end):
    # A consecutive prefix and a stride cover every possible separation.
    start = max(0, end - 4097)
    if end <= 64:
        sample = items
    else:
        sample = items[start:start + 64] + items[start + 64:end - 1:64] + items[end - 1:end]
    return len(set(sample)) < len(sample)


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    if items[0] is items[n // 2] is items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    memo = None
    previous = None
    consumed = 0
    for start in range(0, n, 4097):
        reuse = _repeats(items, min(start + 4097, n))
        if reuse and memo is None:
            from functools import lru_cache
            # Wrap a local function so decorator metadata never touches the caller.
            memo = lru_cache(None if n <= 4096 else 4096)(lambda key: function(key))
        if start and reuse != previous:
            if not consumed:
                from itertools import islice
                source = iter(items)
                output = []
            segment = islice(source, start - consumed)
            output.extend(map(memo if previous else function, segment))
            if len(output) != start:
                raise RuntimeError("map callback raised StopIteration")
            consumed = start
        previous = reuse

    call = memo if previous else function
    if not consumed:
        return _direct(call, items)
    output.extend(map(call, source))
    if len(output) != n:
        raise RuntimeError("map callback raised StopIteration")
    return tuple(output)
