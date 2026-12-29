"""Batch two total maps with an optimistic small dictionary at each stage."""


def _group(values, batch):
    n = len(values)
    step = 1 << (n.bit_length() // 2)
    probe = values[:step] + values[step::step]
    keys = dict.fromkeys(probe)
    if len(probe) - len(keys) < 2:
        return tuple(batch(values))

    # With moderate repetition, collect the complete vocabulary before work.
    # With many repeats, the sample alone may cover the entire batch.
    if 2 * len(keys) > len(probe):
        keys = dict.fromkeys(values)
        if 16 * len(keys) >= 15 * n:
            del keys
            return tuple(batch(values))

    # Replace values without changing the keys being iterated.
    keys.update(zip(keys, batch(keys)))
    try:
        return tuple(map(keys.__getitem__, values))
    except KeyError:
        # No callbacks run during projection. Only a missing key can fail.
        pass

    # Reuse the full dictionary and evaluate only its unseen keys.
    full = dict.fromkeys(values)
    for key in keys:
        del full[key]
    full.update(zip(full, batch(full)))
    full.update(keys)
    return tuple(map(full.__getitem__, values))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if n == 1 or (items[0] == items[1] == items[-1] and items.count(items[0]) == n):
        return (finish(prepare(items[0])),) * n
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_batch(keys):
        return map(finish, keys)

    def prepare_batch(keys):
        stream = map(prepare, keys)
        size = len(keys)
        if size < 16:
            return map(finish, stream)
        values = tuple(stream)
        first = values[0]
        if first == values[1] == values[-1] and values.count(first) == size:
            return (finish(first),) * size
        return _group(values, finish_batch)

    return _group(items, prepare_batch)
