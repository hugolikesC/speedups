"""Reduce repeated prefixes or equal keys at either stage of a total map."""


def _plan(rows):
    n = len(rows)
    # Sample both ends. Only an exact check can authorize a shorter period.
    side = int(n ** 0.5)
    sample = rows[:side] + rows[-side:]
    width = len(set(sample))
    if width == len(sample):
        return rows, None
    if width == 1:
        if rows.count(rows[0]) == n:
            return rows[:1], None
    elif (rows[width] == rows[0] and rows[-1] == rows[(n - 1) % width]
          and rows[width:] == rows[:-width]):
        return rows[:width], None

    keys = dict.fromkeys(rows)
    return keys, keys


def _expand(rows, table, results):
    if table is None:
        copies, tail = divmod(len(rows), len(results))
        return results * copies + results[:tail]
    # The existing keys stay in first-occurrence order as their values change.
    table.update(zip(table, results))
    return tuple(map(table.__getitem__, rows))


def run(prepare, finish, items):
    n = len(items)
    if n <= 8:
        if not n:
            return ()
        if n == 1:
            return (finish(prepare(items[0])),)
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (finish(prepare(items[0])),) * n
        if n == 2 or (items[0] == items[2] and items[2:] == items[:-2]):
            a, b = prepare(items[0]), prepare(items[1])
        else:
            values = tuple(map(prepare, items))
            if values[0] != values[2] or values[2:] != values[:-2]:
                return tuple(map(finish, values))
            a, b = values[:2]
        left = finish(a)
        if a == b:
            return (left,) * n
        pair = left, finish(b)
        return pair if n == 2 else (pair * ((n + 1) // 2))[:n]

    raw, outer = _plan(items)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n
    values = tuple(map(prepare, raw))
    middle, inner = _plan(values)
    if len(middle) == 1:
        return (finish(values[0]),) * n
    results = tuple(map(finish, middle))
    if len(results) != len(values):
        results = _expand(values, inner, results)
    if len(results) != n:
        results = _expand(items, outer, results)
    return results
