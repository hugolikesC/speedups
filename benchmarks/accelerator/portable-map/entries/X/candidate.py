"""Leave distinct jobs on one map and reuse results in repetitive blocks."""


def _direct(function, items):
    output = tuple(map(function, items))
    if len(output) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return output


def _reuse(function, block, cache):
    size = len(block)
    # The first recurrence suggests a period. Verify the entire overlap.
    try:
        period = block.index(block[0], 1, size // 2 + 1)
    except ValueError:
        pass
    else:
        if block[-1] == block[-1 - period] and block[period:] == block[:-period]:
            block = block[:period]

    values = None
    if cache:
        try:
            values = tuple(map(cache.__getitem__, block))
        except KeyError:
            pass
    if values is None:
        try:
            for key in dict.fromkeys(block):
                if key not in cache:
                    cache[key] = function(key)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
        values = tuple(map(cache.__getitem__, block))

    if len(cache) > 2048:
        cache.clear()
    if len(block) == size:
        return values
    copies, tail = divmod(size, len(block))
    return values * copies + values[:tail]


def run(function, items):
    size = len(items)
    if size < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not bytes and kind is not str:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    output = None
    for start in range(0, size, 2048):
        end = min(start + 2048, size)
        # Neighbor pairs sample both adjacent duplicates and longer cycles.
        stride = max(3, (end - start) // 64)
        sample = items[start:end:stride] + items[start + 1:end:stride]
        if len(sample) >= 16 and 16 * len(set(sample)) <= 15 * len(sample):
            if output is None:
                output = []
                cache = {}
                for pos in range(0, start, 2048):
                    output.extend(_direct(function, items[pos:pos + 2048]))
            output.extend(_reuse(function, items[start:end], cache))
        elif output is not None:
            output.extend(_direct(function, items[start:end]))
    return _direct(function, items) if output is None else tuple(output)
