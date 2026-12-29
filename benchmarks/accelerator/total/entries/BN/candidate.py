def _reduce(keys):
    n = len(keys)
    if n < 16:
        return keys, 0, None
    # A prefix of width w and the grid meet every period up to n - w.
    w = int(n ** 0.5)
    sample = keys[:w] + keys[w:-w:w] + keys[-w:]
    repeats = len(sample) - len(set(sample))
    if not repeats:
        return keys, 0, None
    if repeats == len(sample) - 1 and keys.count(keys[0]) == n:
        return keys[:1], 1, None
    front = 0
    for anchor in (0, w - 1):
        try:
            gap = keys.index(keys[anchor], anchor + 1, n - w + anchor + 1) - anchor
        except ValueError:
            break
        if not anchor:
            front = gap
        middle = (n - gap) // 2
        if (keys[0] == keys[gap] and keys[-1] == keys[-1 - gap]
                and keys[middle] == keys[middle + gap] and keys[:-gap] == keys[gap:]):
            return keys[:gap], gap, None

    if repeats * 4 < len(sample):
        # A negative gap means a prefix can be restored from a later copy.
        try:
            back = n - 1 - keys.index(keys[-1], 0, n - 1)
        except ValueError:
            back = 0
        for shift in (-front, back):
            gap = abs(shift)
            span = min(gap, n - gap)
            while span >= w:
                a = 0 if shift < 0 else n - gap - span
                b = a + gap
                tip = span - 1 if shift < 0 else 0
                if keys[a + tip] == keys[b + tip] and keys[a:a + span] == keys[b:b + span]:
                    return (keys[span:] if shift < 0 else keys[:-span]), shift, None
                span //= 2

    if repeats >= 3:
        table = dict.fromkeys(keys)
        if 4 * len(table) <= 3 * n:
            return table, 0, table
    return keys, 0, None


def _expand(keys, values, gap, table):
    if table is not None:
        from operator import itemgetter
        table.update(zip(table, values))
        return itemgetter(*keys)(table)
    if not gap:
        return values
    if gap < 0:
        return values[-gap - (len(keys) - len(values)):-gap] + values
    if len(values) == gap:
        copies, tail = divmod(len(keys), gap)
        return values * copies + values[:tail]
    return values + values[-gap:len(keys) - gap]


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    raw, outer_gap, outer_table = _reduce(items)
    prepared = tuple(map(prepare, raw))
    work, inner_gap, inner_table = _reduce(prepared)
    rows = _expand(prepared, tuple(map(finish, work)), inner_gap, inner_table)
    return _expand(items, rows, outer_gap, outer_table)
