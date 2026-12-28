"""One-shot map with a short direct path and local repeat detection."""


def _direct(function, items):
    result = tuple(map(function, items))
    # The tuple iterator cannot finish early. A callback can stop map.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, block, saved):
    first = block[0]
    if first == block[-1] and block.count(first) == len(block):
        if first not in saved:
            if len(saved) == 4096:
                saved.clear()
            saved[first] = function(first)
        return (saved[first],) * len(block)

    if saved and first in saved:
        try:
            return tuple(map(saved.__getitem__, block))
        except KeyError:
            pass  # Only lookups ran, so no callback work needs repeating.

    if first not in block[1:129] and block[-1] not in block[-129:-1]:
        return _direct(function, block)

    if len(saved) > 3072:
        saved.clear()
    for key in dict.fromkeys(block):
        if key not in saved:
            saved[key] = function(key)
    return tuple(map(saved.__getitem__, block))


def run(function, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (function(items[0]),)
        if n == 2:
            return (function(items[0]), function(items[1]))
        if n < 16:
            return _direct(function, items)

        kind = type(items[0])
        if kind is not int and kind is not str and kind is not bytes:
            return _direct(function, items)
        for item in items:
            if type(item) is not kind:
                return _direct(function, items)

        if n <= 1024:
            return _block(function, items, {})
        first = items[0]
        if first == items[-1] and items.count(first) == n:
            return (function(first),) * n

        saved = {}
        output = []
        previous = None
        for start in range(0, n, 1024):
            block = items[start:start + 1024]
            if block != previous:
                previous = block
                reply = _block(function, block, saved)
            output.extend(reply)
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
