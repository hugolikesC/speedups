"""Two opportunities to gather answers from a small observed vocabulary."""


def _project(values, sample, resolve):
    keys = dict.fromkeys(sample)
    if len(keys) == len(sample):
        return resolve(values)

    # All projection calls have multiple positions. Even a one-key table
    # therefore gives a tuple from itemgetter.
    values = tuple(values)
    if len(keys) == 1 and values.count(values[0]) == len(values):
        return tuple(resolve((values[0],))) * len(values)

    if 4 * len(keys) > len(sample):
        keys = dict.fromkeys(values)
        if 8 * len(keys) >= 7 * len(values):
            return resolve(values)

    from operator import itemgetter
    gather = itemgetter(*values)
    answers = dict(zip(keys, resolve(keys)))
    try:
        return gather(answers)
    except KeyError:
        # Only lookup is speculative. Keep every answer already computed.
        missing = dict.fromkeys(values)
        for key in keys:
            del missing[key]
    answers.update(zip(missing, resolve(missing)))
    return gather(answers)


def _finish(prepare, finish, keys):
    n = len(keys)
    if n < 36:
        return map(finish, map(prepare, keys))

    from itertools import chain, islice
    keys = tuple(keys)
    width = int(n ** 0.5)
    left = tuple(map(prepare, keys[:width]))
    right = tuple(map(prepare, keys[-width:]))
    middle = map(prepare, islice(keys, width, n - width))
    ordered = chain(left, middle, right)
    return _project(ordered, left + right, lambda codes: map(finish, codes))


def run(prepare, finish, items):
    n = len(items)
    if n < 36:
        if n and items[0] == items[-1] and items.count(items[0]) == n:
            return (finish(prepare(items[0])),) * n
        return tuple(map(finish, map(prepare, items)))

    stride = int(n ** 0.5)
    sample = items[::stride] + items[1::stride]
    return tuple(_project(items, sample, lambda keys: _finish(prepare, finish, keys)))
