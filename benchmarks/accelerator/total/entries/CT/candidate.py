"""Detect long periods with a sparse set of offsets at each stage."""


def _reduce(values, backward):
    n = len(values)
    width = int(n ** 0.5)
    # A run of width consecutive offsets and the multiples of width.
    if backward:
        cut = -width - 1
        sample = values[:cut:-1] + values[cut::-width]
    else:
        sample = values[:width] + values[width::width]
    if len(set(sample)) == len(sample):
        return values, n

    first = {}
    head = values[:width]
    for i, key in enumerate(sample):
        offset = i if i < width else (i - width + 1) * width
        gap = offset - first.setdefault(key, offset)
        if not gap or values[gap] != values[0] or values[-gap - 1] != values[-1]:
            continue
        if values[gap:gap + width] != head:
            continue
        # At most one full check, even if many sample pairs agree.
        if gap == 1:
            exact = values.count(values[0]) == n
        else:
            exact = values[gap:] == values[:-gap]
        if exact:
            return values[:gap], gap
        break

    keys = dict.fromkeys(values)
    if 8 * len(keys) > 7 * n:
        return values, n
    return keys, 0


def _expand(original, keys, gap, results):
    if gap == len(original):
        return results
    if gap:
        copies, extra = divmod(len(original), gap)
        period = tuple(results)
        return period * copies + period[:extra]
    # Both iterators keep their key order while only existing values change.
    keys.update(zip(keys, results))
    return map(keys.__getitem__, original)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    raw, gap = _reduce(items, False)
    if len(raw) < 16:
        results = map(finish, map(prepare, raw))
    else:
        prepared = tuple(map(prepare, raw))
        middle, shift = _reduce(prepared, True)
        results = _expand(prepared, middle, shift, map(finish, middle))
    return tuple(_expand(items, raw, gap, results))
