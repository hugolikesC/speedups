"""Map in order, retaining one block of results across changes in traffic."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map treats StopIteration from the callback as ordinary exhaustion.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _blocks(function, items):
    output = []
    saved = {}
    pending = None
    previous = ()
    for start in range(0, len(items), 2048):
        block = items[start:start + 2048]
        if block == previous:
            output.extend(output[-len(block):])
            continue
        previous = block
        if saved and pending is None:
            try:
                output.extend(map(saved.__getitem__, block))
                continue
            except KeyError:
                # Only lookups ran, so retrying cannot repeat a callback.
                del output[start:]

        keys = dict.fromkeys(block)
        distinct = len(keys) == len(block)
        overlap = bool(saved) and not keys.keys().isdisjoint(saved)
        if distinct and not overlap:
            # The output already holds one value per key in insertion order.
            output.extend(_direct(function, block))
            saved, pending = keys, start
            continue

        if overlap and pending is not None:
            for pos, key in enumerate(saved, pending):
                saved[key] = output[pos]
        for key in keys:
            keys[key] = saved[key] if overlap and key in saved else function(key)
        if distinct:
            output.extend(keys.values())
        else:
            output.extend(map(keys.__getitem__, block))
        saved, pending = keys, None
    return tuple(output)


def run(function, items):
    size = len(items)
    if not size:
        return ()
    if size < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for value in items:
        if type(value) is not kind:
            return _direct(function, items)

    try:
        first = items[0]
        if first == items[-1] and items.count(first) == size:
            return (function(first),) * size
        if size > 4096:
            return _blocks(function, items)
        keys = dict.fromkeys(items)
        if len(keys) == size:
            return _direct(function, items)
        for key in keys:
            keys[key] = function(key)
        return tuple(map(keys.__getitem__, items))
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
