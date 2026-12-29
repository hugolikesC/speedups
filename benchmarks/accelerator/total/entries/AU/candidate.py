"""Collapse repeated keys independently at two total mapping stages."""


def _table(values):
    n = len(values)
    if n > 64:
        # A prefix and a grid catch any period leaving a full stride of overlap.
        step = int(n ** 0.5)
        sample = values[:step] + values[step::step]
        if len(set(sample)) == len(sample):
            return None
    distinct = dict.fromkeys(values)
    if 4 * len(distinct) <= 3 * n:
        return distinct
    return None


def _expand(table, values):
    if len(values) < 512:
        return tuple(map(table.get, values))
    from operator import itemgetter
    return itemgetter(*values)(table)


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    first = items[0]
    if n == 1 or (first == items[-1] and items.count(first) == n):
        return (finish(prepare(first)),) * n
    if n == 2:
        a, b = prepare(first), prepare(items[1])
        result = finish(a)
        return result, result if a == b else finish(b)

    raw = _table(items) if n >= 8 else None
    prepared = tuple(map(prepare, raw or items))
    m = len(prepared)
    first = prepared[0]
    if first == prepared[-1] and prepared.count(first) == m:
        return (finish(first),) * n

    shared = _table(prepared) if m >= 8 else None
    if shared is not None:
        # Updating existing values keeps key order and reuses the table.
        shared.update(zip(shared, map(finish, shared)))
        if raw is None:
            return _expand(shared, prepared)
        results = map(shared.get, prepared)
    else:
        results = map(finish, prepared)

    if raw is None:
        return tuple(results)
    raw.update(zip(raw, results))
    return _expand(raw, items)
