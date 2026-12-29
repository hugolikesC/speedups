"""Sample for repetition, then gather answers from ordered dictionaries."""


def _index(keys):
    n = len(keys)
    if n < 2:
        return None
    if keys[0] == keys[1] == keys[-1] and keys.count(keys[0]) == n:
        return {keys[0]: None}
    if n >= 32:
        # A contiguous strip and a spaced sample can intersect even when
        # neither sample alone contains two copies of a recurring key.
        side = int(n ** 0.5)
        probe = keys[:side] + keys[side:-side:side] + keys[-side:]
        if len(probe) - len(set(probe)) < 3:
            return None
    # A small second stage after grouping inputs can be checked in full.
    table = dict.fromkeys(keys)
    if 8 * len(table) <= 7 * n:
        return table
    return None


def _expand(table, keys, answers):
    if len(table) == 1:
        return (next(iter(answers)),) * len(keys)
    from operator import itemgetter
    # Replace only values, preserving the key order used to compute answers.
    table.update(zip(table, answers))
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))

    raw = _index(items)
    prepared = tuple(map(prepare, items if raw is None else raw))
    middle = _index(prepared)
    if middle is None:
        answers = map(finish, prepared)
    else:
        answers = _expand(middle, prepared, map(finish, middle))

    if raw is None:
        return tuple(answers)
    return _expand(raw, items, answers)
