"""Build one ordered answer tuple, sharing work at either stage."""


def _index(keys):
    n = len(keys)
    if n < 16:
        table = dict.fromkeys(keys)
        return table if len(table) < n else None
    # Both ends and a grid. A periodic sequence can match the first
    # stride against a grid point even when its period exceeds the stride.
    step = 1 << (n.bit_length() // 2)
    sample = keys[:step] + keys[step:-step:step] + keys[-step:]
    if len(set(sample)) < len(sample):
        return dict.fromkeys(keys)
    return None


def _gather(keys, table):
    if len(keys) < 16:
        return tuple(map(table.__getitem__, keys))
    from operator import itemgetter
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    n = len(items)
    if n < 2:
        return tuple(map(finish, map(prepare, items)))

    if items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    raw = _index(items)
    middle = tuple(map(prepare, raw if raw is not None else items))
    m = len(middle)
    if middle[0] == middle[-1] == middle[m // 2] and middle.count(middle[0]) == m:
        return (finish(middle[0]),) * n

    answers = _index(middle)
    if answers is not None:
        # Updating only existing values leaves both key iterators in order.
        answers.update(zip(answers, map(finish, answers)))
        if raw is None:
            return _gather(middle, answers)
        results = map(answers.__getitem__, middle)
    else:
        results = map(finish, middle)
        if raw is None:
            return tuple(results)

    # Fold the second lookup into the first before expanding repeated items.
    raw.update(zip(raw, results))
    del middle, results, answers
    return _gather(items, raw)
