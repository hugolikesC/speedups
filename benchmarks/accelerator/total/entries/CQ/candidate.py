"""Speculate that a small sample contains every key, then verify by lookup."""


def _expand(values, table):
    if len(values) < 256:
        return tuple(map(table.__getitem__, values))
    from operator import itemgetter
    return itemgetter(*values)(table)


def _stage(values, evaluate):
    n = len(values)
    if n < 2:
        return tuple(evaluate(values))

    # Combine neighboring and widely spaced values. No callbacks yet.
    if n <= 32:
        sample = values
    else:
        step = int(n ** 0.5) // 2
        sample = values[:8] + values[8:-8:step] + values[-8:]
    keys = dict.fromkeys(sample)
    count = len(keys)
    if count == len(sample):
        return tuple(evaluate(values))
    if count == 1 and (n == len(sample) or values.count(values[0]) == n):
        return tuple(evaluate(keys)) * n

    # With less concentrated keys, establish the full set before working.
    if len(sample) < n and (count == 1 or count * 6 > len(sample)):
        keys = dict.fromkeys(values)
    if len(keys) * 4 > n * 3:
        return tuple(evaluate(values))

    answers = dict(zip(keys, evaluate(keys)))
    try:
        return _expand(values, answers)
    except KeyError:
        # Only the projection can miss. Complete the table without
        # evaluating a sampled representative a second time.
        missing = dict.fromkeys(values)
        for key in keys:
            del missing[key]
        answers.update(zip(missing, evaluate(missing)))
        return _expand(values, answers)


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        if not n:
            return ()
        if n == 1 or (items[0] == items[-1] and items.count(items[0]) == n):
            return (finish(prepare(items[0])),) * n
        return tuple(map(finish, map(prepare, items)))

    def finish_many(values):
        return map(finish, values)

    def both(keys):
        return _stage(tuple(map(prepare, keys)), finish_many)

    return _stage(items, both)
