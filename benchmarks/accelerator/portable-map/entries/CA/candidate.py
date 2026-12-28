"""Use a bounded lookup only in regions with evidence of recurring keys."""


def _checked(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _recurs(items, start, end):
    # Adjacent probes cover runs. Spaced probes reach beyond the local prefix.
    stride = 32 if end - start >= 512 else 8
    split = start + stride
    probes = items[start:split] + items[split:end:stride]
    return len(set(probes)) + 1 < len(probes)


def run(function, items):
    n = len(items)
    if n < 32:
        return _checked(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _checked(function, items)
    for item in items:
        if type(item) is not kind:
            return _checked(function, items)

    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return _checked(function, items[:1]) * n

    # Balance the regions to avoid choosing a route from a tiny last sample.
    regions = (n + 2047) // 2048
    cached = output = None
    active = False
    begin = 0
    for i in range(regions):
        start = i * n // regions
        end = (i + 1) * n // regions
        reuse = _recurs(items, start, end)
        if reuse == active:
            continue

        # Adjacent regions using the same route share one native map loop.
        if start:
            if output is None:
                from itertools import islice
                source = iter(items)
                output = []
            worker = cached if active else function
            output.extend(map(worker, islice(source, start - begin)))
            if len(output) != start:
                raise RuntimeError("callback raised StopIteration")
        begin, active = start, reuse
        if active and cached is None:
            from functools import lru_cache
            limit = None if n <= 4096 else 4096
            cached = lru_cache(limit)(lambda key: function(key))

    worker = cached if active else function
    if output is None:
        return _checked(worker, items)
    output.extend(map(worker, source))
    if len(output) != n:
        raise RuntimeError("callback raised StopIteration")
    return tuple(output)
