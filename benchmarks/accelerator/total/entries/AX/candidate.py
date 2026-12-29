"""Discover small key sets and expand complete answers by bulk lookup."""


def _group(keys, evaluate):
    n = len(keys)
    small = n <= 64
    if small:
        sample = keys
    else:
        # A stride and a dense final strip sample pairs at every possible lag.
        width = int(n ** 0.5)
        sample = keys[:-width:width] + keys[-width:]
    table = dict.fromkeys(sample)
    size = len(table)
    if size == len(sample):
        return evaluate(keys)
    if size == 1 and (small or keys.count(keys[0]) == n):
        return evaluate(keys[:1]) * n

    # Larger vocabularies need more observations per key before speculation.
    if not small and (size == 1 or size * (1 + size.bit_length()) > len(sample)):
        table = dict.fromkeys(keys)
    if 8 * len(table) > 7 * n:
        return evaluate(keys)

    # evaluate returns a complete tuple in dictionary insertion order.
    # Replacing existing values leaves that order and the set of keys intact.
    table.update(zip(table, evaluate(table)))
    if small:
        return tuple(map(table.__getitem__, keys))

    from operator import itemgetter
    gather = itemgetter(*keys)
    try:
        return gather(table)
    except KeyError:
        # A sampled dictionary can miss a rare key. Preserve every result.
        missing = dict.fromkeys(keys)
        for key in table:
            del missing[key]
        table.update(zip(missing, evaluate(missing)))
        return gather(table)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    def finish_group(values):
        return tuple(map(finish, values))

    def both(group):
        if len(group) < 8:
            return tuple(map(finish, map(prepare, group)))
        return _group(tuple(map(prepare, group)), finish_group)

    return _group(items, both)
