"""Map small jobs directly and reuse equal pages or individual values locally."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("map callback raised StopIteration")
    return values


def _page(function, block, known):
    if known and block[0] in known:
        try:
            return tuple(map(known.__getitem__, block))
        except KeyError:
            pass

    # The differences of these positions cover every possible period.
    probe = block[:16] + block[16:-1:16] + block[-1:] if len(block) > 16 else block
    if len(set(probe)) == len(probe) and known.keys().isdisjoint(probe):
        return _apply(function, block)

    unique = dict.fromkeys(block)
    fresh = tuple(key for key in unique if key not in known) if known else unique
    if len(known) + len(fresh) > 2048:
        keep = {key: known[key] for key in unique if key in known}
        known.clear()
        known.update(keep)
    known.update(zip(fresh, _apply(function, fresh)))
    return tuple(map(known.__getitem__, block))


def run(function, items):
    n = len(items)
    if not n:
        return ()
    if n < 64:
        return _apply(function, items)

    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    for item in items:
        if type(item) is not kind:
            return _apply(function, items)

    if items[0] == items[-1] and items.count(items[0]) == n:
        return _apply(function, items[:1]) * n
    if n <= 256:
        return _page(function, items, {})

    known = {}
    anchors = {}
    output = []
    for start in range(0, n, 256):
        block = items[start:start + 256]
        prefix = block[:16]
        prior = -1
        if not anchors.keys().isdisjoint(prefix):
            for offset, key in enumerate(prefix):
                if key in anchors:
                    prior = anchors[key] - offset
                    break
        if prior >= 0 and items[prior:prior + len(block)] == block:
            # An overlapping match proves that the completed part repeats.
            copy = output[prior:prior + len(block)]
            if len(copy) < len(block):
                copy = (copy * (1 + len(block) // len(copy)))[:len(block)]
            output.extend(copy)
        else:
            output.extend(_page(function, block, known))
        if len(anchors) > 1008:
            anchors.clear()
        anchors.update(zip(block[::16], range(start, start + len(block), 16)))
    return tuple(output)
