"""Resolve distinct keys in bulk and gather immutable answers by position."""


def _resolve(keys, batch):
    n = len(keys)
    if n < 24:
        return tuple(batch(keys))

    # Sample disjoint positions, both nearby and spread across the request.
    step = int(n ** 0.5)
    sample = keys[:step] + keys[step::step]
    table = dict.fromkeys(sample)
    distinct = len(table)
    if len(sample) - distinct < 3:
        return tuple(batch(keys))
    if distinct == 1 and keys.count(keys[0]) == n:
        return tuple(batch(table)) * n

    from operator import itemgetter
    if 4 * distinct <= len(sample):
        # A dense sample may already contain the entire vocabulary.
        table.update(zip(table, batch(table)))
        gather = itemgetter(*keys)
        try:
            return gather(table)
        except KeyError:
            pass
        # Only a built-in lookup was attempted in the try block.
        from itertools import filterfalse
        rest = tuple(filterfalse(table.__contains__, dict.fromkeys(keys)))
        table.update(zip(rest, batch(rest)))
        return gather(table)

    table = dict.fromkeys(keys)
    if 4 * len(table) > 3 * n:
        return tuple(batch(keys))
    # Updating values leaves the iteration order of existing keys unchanged.
    table.update(zip(table, batch(table)))
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    if len(items) < 24:
        return tuple(map(finish, map(prepare, items)))

    def final(keys):
        return map(finish, keys)

    def both(keys):
        return _resolve(tuple(map(prepare, keys)), final)

    return _resolve(items, both)
