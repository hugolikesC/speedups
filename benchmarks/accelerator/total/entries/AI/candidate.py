"""Find recurring keys at either stage by sampling a range of separations."""


def _plan(keys):
    n = len(keys)
    if n < 8:
        return None
    width = 1 << (n.bit_length() // 2)
    # Each possible lag occurs between two positions in this sample.
    sample = keys[:width] + keys[width:-width:width] + keys[-width:]
    seeds = dict.fromkeys(sample)
    if len(seeds) == len(sample):
        return None
    if 2 * len(seeds) <= len(sample):
        return seeds
    # With weak evidence, check the total saving before evaluating any keys.
    full = dict.fromkeys(keys)
    return full if 4 * len(full) <= 3 * n else None


def _gather(keys, table, missing):
    if len(table) == 1 and keys.count(keys[0]) == len(keys):
        return (table[keys[0]],) * len(keys)

    from operator import itemgetter
    collect = itemgetter(*keys)
    try:
        return collect(table)
    except KeyError:
        pass

    # Only the lookup above can signal incomplete coverage. Keep every answer.
    for key in dict.fromkeys(keys):
        if key not in table:
            table[key] = missing(key)
    return collect(table)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))
    raw = _plan(items)
    keys = tuple(map(prepare, items if raw is None else raw))
    middle = _plan(keys)
    if middle is None:
        answers = tuple(map(finish, keys))
    else:
        for key in middle:
            middle[key] = finish(key)
        answers = _gather(keys, middle, finish)

    if raw is None:
        return answers
    raw.update(zip(raw, answers))

    def missing(item):
        nonlocal middle
        if middle is None:
            middle = dict(zip(keys, answers))
        value = prepare(item)
        if value not in middle:
            middle[value] = finish(value)
        return middle[value]

    return _gather(items, raw, missing)
