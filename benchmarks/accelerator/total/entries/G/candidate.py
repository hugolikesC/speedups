def _pack(values, raw_stage):
    """Return the retained keys and a plan for restoring omitted positions."""
    n = len(values)
    if n > 1 and values[0] == values[1]:
        if values[0] == values[-1] and values.count(values[0]) == n:
            return values[:1], None
        gap = (n // 16) | 1
        if n >= 64 and values[:-1:gap] == values[1::gap]:
            from itertools import groupby
            heads, counts = [], []
            limit = n // 16
            for key, group in groupby(values):
                if len(heads) == limit:
                    break
                heads.append(key)
                counts.append(len(list(group)))
            else:
                if len(heads) < 3:
                    return heads, (None, None, counts)
                table = dict.fromkeys(heads)
                if len(table) == len(heads):
                    return heads, (None, None, counts)
                return table, (table, heads, counts)
    if n < 16:
        return values, None

    # Each filled grid cell covers all offsets modulo step. Stagger the
    # two stages so a missed raw repeat can still save a finish call.
    step = int(n ** 0.5)
    a = 0 if raw_stage else n // (3 * step) * step
    b = n // (2 * step) * step if raw_stage else 2 * a
    sample = values[::step] + values[a + 1:a + step] + values[b + 1:b + step]
    if len(set(sample)) == len(sample):
        return values, None
    table = dict.fromkeys(values)
    if 4 * len(table) > 3 * n:
        return values, None
    return table, (table, values, None)


def _expand(plan, answers):
    if plan is None:
        return answers
    table, keys, counts = plan
    if table is not None:
        table.update(zip(table, answers))
        answers = map(table.__getitem__, keys)
    if counts is None:
        return answers
    out = []
    for count, answer in zip(counts, answers):
        out.extend((answer,) * count)
    return out


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        if n < 2:
            return (finish(prepare(items[0])),) if n else ()
        return tuple(map(finish, map(prepare, items)))

    raw, outer = _pack(items, True)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n
    middle = tuple(map(prepare, raw))
    keys, inner = _pack(middle, False)
    if len(keys) == 1:
        return (finish(middle[0]),) * n
    answers = _expand(inner, map(finish, keys))
    return tuple(_expand(outer, answers))
