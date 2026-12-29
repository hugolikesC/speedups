"""Select and collapse a repeated interval independently at each stage."""


def _bulk(keys, apply):
    table = dict.fromkeys(keys)
    if len(table) == 1:
        return tuple(apply(table)) * len(keys)
    if 4 * len(table) > 3 * len(keys):
        return apply(keys)
    # Both iterators see the same insertion order. Only values are replaced.
    table.update(zip(table, apply(table)))
    return map(table.__getitem__, keys)


def _route(keys, apply):
    n = len(keys)
    if n < 8:
        return apply(keys)

    last = keys[-1]
    copies = keys.count(last)
    if copies == n:
        return tuple(apply(keys[:1])) * n

    # A unique tail need not mean the rest was unique. For long sequences,
    # look across the interior before paying for a full dictionary.
    if copies == 1 and n >= 256:
        sample = keys[::(n + 63) // 64]
        if len(set(sample)) == len(sample):
            return apply(keys)

    first = keys[0]
    if first == last:
        return _bulk(keys, apply)
    head = keys.count(first)
    if head == copies == 1 and n < 256:
        return apply(keys)

    # Keep a long, apparently distinct stretch out of the dictionary.
    if n >= 64:
        if head == 1 and copies > 1:
            start = keys.index(last)
            if 8 * start >= n:
                return tuple(apply(keys[:start])) + tuple(_bulk(keys[start:], apply))
        elif copies == 1 and head > 1:
            gap = keys[::-1].index(first)
            if 8 * gap >= n:
                return tuple(_bulk(keys[:-gap], apply)) + tuple(apply(keys[-gap:]))
    return _bulk(keys, apply)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    def complete(values):
        return map(finish, values)

    def transform(keys):
        return _route(tuple(map(prepare, keys)), complete)

    return tuple(_route(items, transform))
