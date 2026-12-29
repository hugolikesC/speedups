"""Gather from sampled keys and complete the dictionary on a miss."""


def _resolve(keys, evaluate):
    n = len(keys)
    if n < 2:
        return evaluate(keys)
    first = keys[0]
    if first == keys[1] == keys[-1] and keys.count(first) == n:
        return evaluate(keys[:1]) * n

    # Every sampled position is distinct. Keep short runs at both ends.
    if n <= 24:
        sample = keys
    else:
        step = max(4, (n + 63) // 64)
        sample = keys[:8] + keys[8:-8:step] + keys[-8:]
    table = dict.fromkeys(sample)
    size, distinct = len(sample), len(table)
    # Project the sample's repeat rate onto all positions as a cost hint.
    if 3 * n * (size - distinct) < size * distinct:
        return evaluate(keys)

    # A one-key sample here is known incomplete from the count above.
    # Also enumerate all keys when the sample has only moderate repetition.
    if size < n and (distinct == 1 or 4 * distinct > size):
        table = dict.fromkeys(keys)
        if 8 * len(table) > 7 * n:
            return evaluate(keys)
    from operator import itemgetter
    gather = itemgetter(*keys)
    table.update(zip(table, evaluate(table)))
    try:
        return gather(table)
    except KeyError:
        pass

    # The gather found an unseen key. Fill every gap in one more pass.
    unseen = dict.fromkeys(keys)
    for key in table:
        del unseen[key]
    table.update(zip(unseen, evaluate(unseen)))
    return gather(table)


def run(prepare, finish, items):
    if len(items) < 8:
        if items and items.count(items[0]) == len(items):
            return (finish(prepare(items[0])),) * len(items)
        return tuple(map(finish, map(prepare, items)))

    def finish_values(values):
        return tuple(map(finish, values))

    def solve(raw):
        prepared = tuple(map(prepare, raw))
        return _resolve(prepared, finish_values)

    return _resolve(items, solve)
