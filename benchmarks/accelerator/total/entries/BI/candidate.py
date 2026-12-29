"""Use spaced representatives to cover recurring keys at either stage."""


def _expand(values, apply):
    n = len(values)
    if n < 2:
        return apply(values)
    if values[0] == values[-1] == values[n // 2] and values.count(values[0]) == n:
        return apply(values[:1]) * n
    if n < 32:
        return apply(values)

    # Matching pairs are a reason to try a stride, never proof of coverage.
    half = n // 2
    if (values[0] == values[3] and values[-1] == values[-4]
            and values[half] == values[half + 1]):
        step = 4
        if values[0] == values[15] and values[-1] == values[-16]:
            step = 16
        elif values[0] == values[7] and values[-1] == values[-8]:
            step = 8
        table = dict.fromkeys(values[::step])
        table[values[-1]] = None
    else:
        # Change stride halfway to avoid repeatedly sampling one phase.
        sample = values[:8] + values[8:half:16] + values[half:-8:17] + values[-8:]
        table = dict.fromkeys(sample)
        if len(table) == len(sample):
            return apply(values)
        if 2 * len(table) > len(sample):
            table = dict.fromkeys(values)
            if 8 * len(table) > 7 * n:
                return apply(values)

    # A single sampled key cannot cover this nonconstant sequence.
    if len(table) == 1:
        table = dict.fromkeys(values)
    table.update(zip(table, apply(table)))
    try:
        return tuple(map(table.__getitem__, values))
    except KeyError:
        # Repair once. Only the lookup above can raise this miss.
        missing = dict.fromkeys(values)
        for key in table:
            del missing[key]
        table.update(zip(missing, apply(missing)))
        return tuple(map(table.__getitem__, values))


def run(prepare, finish, items):
    if len(items) < 32:
        if items and items[0] == items[-1] and items.count(items[0]) == len(items):
            return (finish(prepare(items[0])),) * len(items)
        return tuple(map(finish, map(prepare, items)))

    def complete(prepared):
        return tuple(map(finish, prepared))

    def both(keys):
        return _expand(tuple(map(prepare, keys)), complete)

    return _expand(items, both)
