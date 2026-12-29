"""Find distant repeats by sampling a pair at every possible separation."""


def _collision(keys):
    # First and last bands plus a stride. For every lag d, the first
    # sampled position j >= d has j - d inside the first band.
    step = int(len(keys) ** 0.5)
    sample = keys[:step] + keys[step:-step:step] + keys[-step:]
    return len(set(sample)) < len(sample)


def _reduce(keys):
    n = len(keys)
    if n < 2:
        return keys, None
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        return keys[:1], None
    if not _collision(keys):
        return keys, None

    # The sample only suggests work. Check the entire proposed period.
    try:
        period = keys.index(keys[0], 1, n // 2 + 1)
    except ValueError:
        period = 0
    if (period > 1 and keys[period + 1] == keys[1]
            and keys[period:] == keys[:-period]):
        keys = keys[:period]
        if not _collision(keys):
            return keys, None

    table = dict.fromkeys(keys)
    if 8 * len(table) > 7 * len(keys):
        return keys, None
    return table, keys


def _restore(size, source, order, answers):
    if order is not None:
        from operator import itemgetter
        # Only replace values, keeping the dictionary's key order intact.
        source.update(zip(source, answers))
        row = itemgetter(*order)(source)
    else:
        row = tuple(answers)
    if len(row) == size:
        return row
    copies, tail = divmod(size, len(row))
    return row * copies + row[:tail]


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))
    raw, raw_order = _reduce(items)
    prepared = tuple(map(prepare, raw))
    middle, middle_order = _reduce(prepared)
    answers = map(finish, middle)
    if len(middle) != len(prepared):
        answers = _restore(len(prepared), middle, middle_order, answers)
    return _restore(len(items), raw, raw_order, answers)
