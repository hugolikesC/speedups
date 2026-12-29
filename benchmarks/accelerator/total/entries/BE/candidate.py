"""Try a complete gather from a small set of known keys before indexing all rows."""


def _reuse(keys, table, sampled, evaluate):
    if len(table) == 1 and keys.count(keys[0]) == len(keys):
        return tuple(evaluate(table)) * len(keys)

    from operator import itemgetter

    gather = itemgetter(*keys)
    # Filling existing keys changes only values, preserving iteration order.
    if 1 < len(table) and 4 * len(table) <= sampled:
        # A small working set might already be fully represented.
        table.update(zip(table, evaluate(table)))
        try:
            return gather(table)
        except KeyError:
            pass
        # One repair only, even if the first unseen key came very late.
        missing = dict.fromkeys(keys)
        for key in table:
            del missing[key]
        missing.update(zip(missing, evaluate(missing)))
        missing.update(table)
        table = missing
    else:
        table = dict.fromkeys(keys)
        table.update(zip(table, evaluate(table)))
    return gather(table)


def _compose(prepare, finish, rows):
    prepared = map(prepare, rows)
    n = len(rows)
    if n < 32:
        return map(finish, prepared)

    from itertools import chain, islice

    # Consume real work once. Stream the rest if the prefix looks diverse.
    head = tuple(islice(prepared, 2 * int(n ** 0.5)))
    table = dict.fromkeys(head)
    values = chain(head, prepared)
    if len(head) - len(table) < 2:
        return map(finish, values)
    return _reuse(tuple(values), table, len(head), lambda unique: map(finish, unique))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))

    step = int(n ** 0.5) // 2
    sample = items[:4] + items[4:-4:step] + items[-4:]
    table = dict.fromkeys(sample)
    if len(sample) - len(table) < 2:
        return tuple(_compose(prepare, finish, items))
    return _reuse(items, table, len(sample),
                  lambda unique: _compose(prepare, finish, unique))
