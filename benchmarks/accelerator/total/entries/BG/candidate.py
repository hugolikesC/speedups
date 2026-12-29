"""Seed a small lookup, then use the ordered gather itself to verify coverage."""


def _resolve(keys, batch):
    n = len(keys)
    if n <= 1:
        return batch(keys)

    # A short contiguous run and a spread through the rest cost O(sqrt(n)).
    width = 1 << (n.bit_length() // 2)
    sample = keys if n < 16 else keys[:width] + keys[width::width]
    table = dict.fromkeys(sample)
    if len(table) == len(sample):
        return batch(keys)
    if len(table) == 1 and (len(sample) == n or keys.count(keys[0]) == n):
        return batch(keys[:1]) * n

    if 4 * len(table) > len(sample):
        # Some reuse, but too many sampled keys to expect complete coverage.
        if len(sample) < n:
            table = dict.fromkeys(keys)
        if 3 * len(table) > 2 * n:
            return batch(keys)

    from operator import itemgetter
    take = itemgetter(*keys)
    known = tuple(table)
    table.update(zip(known, batch(known)))
    try:
        return take(table)
    except KeyError:
        pass

    # An unsampled key occurred. Only the remaining distinct keys need work.
    remaining = dict.fromkeys(keys)
    for key in known:
        del remaining[key]
    missing = tuple(remaining)
    del remaining
    table.update(zip(missing, batch(missing)))
    return take(table)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))

    def complete(values):
        return tuple(map(finish, values))

    def process(records):
        prepared = tuple(map(prepare, records))
        return _resolve(prepared, complete)

    return _resolve(items, process)
