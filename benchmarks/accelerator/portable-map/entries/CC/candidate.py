"""Bounded first-batch reuse with local sampling and ordered reconstruction."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("map callback raised StopIteration")
    return result


def _block(function, items, known):
    size = len(items)
    first = items[0]
    if first == items[-1] and items.count(first) == size:
        if first not in known:
            if len(known) == 4096:
                known.clear()
            known[first] = _direct(function, items[:1])[0]
        return (known[first],) * size

    if known and first in known:
        try:
            return tuple(map(known.__getitem__, items))
        except KeyError:
            pass

    if len(known) + size > 4096:
        known.clear()
    if size >= 256:
        # A consecutive strip at each end catches cycles missed by a stride.
        sample = items[:16] + items[16:-16:16] + items[-16:]
        seen = set(sample)
        if len(seen) == len(sample) and known.keys().isdisjoint(seen):
            return _direct(function, items)

    keys = dict.fromkeys(items)
    missing = [x for x in keys if x not in known] if known else keys
    if len(missing) * 8 >= size * 7:
        return _direct(function, items)
    expected = len(known) + len(missing)
    known.update(zip(missing, map(function, missing)))
    if len(known) != expected:
        raise RuntimeError("map callback raised StopIteration")
    return tuple(map(known.__getitem__, items))


def run(function, items):
    size = len(items)
    if size < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    if not all(type(item) is kind for item in items):
        return _direct(function, items)
    if size <= 4096:
        return _block(function, items, {})

    known = {}
    output = []
    for start in range(0, size, 2048):
        output.extend(_block(function, items[start:start + 2048], known))
    return tuple(output)
