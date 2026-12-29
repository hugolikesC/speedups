"""Find distant repeats using dense ends and a strided interior sample."""


def _reduce(keys):
    n = len(keys)
    if n < 2:
        return keys, False
    if n >= 64:
        # Every positive gap occurs between two of these sample positions.
        step = 1 << ((n.bit_length() - 2) // 2)
        sample = keys[:step] + keys[step:-step:step] + keys[-step:]
        distinct = len(set(sample))
        if distinct == len(sample):
            return keys, False
        if distinct == 1 and keys.count(keys[0]) == n:
            return keys[:1], False

        # A short match only nominates a period. Check all remaining pairs.
        try:
            period = keys.index(keys[0], 1, n // 2 + 1)
        except ValueError:
            pass
        else:
            if (period > 1 and keys[:8] == keys[period:period + 8]
                    and keys[period:] == keys[:-period]):
                return keys[:period], False

    table = dict.fromkeys(keys)
    if len(table) == n:
        return keys, False
    if len(table) == 1:
        return keys[:1], False
    return table, True


def _expand(keys, work, indexed, answers):
    if indexed:
        # Only values change while the dictionary iterators traverse the keys.
        work.update(zip(work, answers))
        return map(work.__getitem__, keys)
    if len(work) == len(keys):
        return answers
    cycle = tuple(answers)
    copies, tail = divmod(len(keys), len(cycle))
    return cycle * copies + cycle[:tail]


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    sources, indexed = _reduce(items)
    if len(sources) == 1:
        return (finish(prepare(items[0])),) * len(items)
    prepared = tuple(map(prepare, sources))
    codes, grouped = _reduce(prepared)
    if len(codes) == 1:
        # A constant intermediate also makes source expansion unnecessary.
        return (finish(prepared[0]),) * len(items)
    results = _expand(prepared, codes, grouped, map(finish, codes))
    return tuple(_expand(items, sources, indexed, results))
