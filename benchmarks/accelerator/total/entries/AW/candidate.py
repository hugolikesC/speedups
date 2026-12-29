"""Group raw and prepared keys independently, with one full-sized gather."""


def _groups(keys):
    n = len(keys)
    if n >= 64:
        # Inspect both ends and adjacent pairs spread through the middle.
        step = 1 << ((n.bit_length() - 1) // 2)
        sample = (keys[:step] + keys[step:-step:step] +
                  keys[step + 1:-step:step] + keys[-step:])
        distinct = len(set(sample))
        if distinct == len(sample):
            return None, False
        if distinct == 1 and keys.count(keys[0]) == n:
            return {keys[0]: None}, False
        # The sample contains d distinct keys. A verified cycle of length
        # d must contain each exactly once, in insertion order.
        d = distinct
        if 1 < d <= step and keys[:4] == keys[d:d + 4]:
            copies, tail = divmod(n, d)
            if keys[:d] * copies + keys[:tail] == keys:
                return dict.fromkeys(keys[:d]), True
    table = dict.fromkeys(keys)
    return (table if 8 * len(table) <= 7 * n else None), False


def _gather(table, keys, periodic):
    if periodic:
        values = tuple(table.values())
        copies, tail = divmod(len(keys), len(values))
        return values * copies + values[:tail]
    if len(keys) < 2048:
        return tuple(map(table.__getitem__, keys))
    from operator import itemgetter
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))

    raw, raw_cycle = _groups(items)
    if raw is not None and len(raw) == 1:
        return (finish(prepare(items[0])),) * n

    middle = tuple(map(prepare, raw or items))
    ready, ready_cycle = _groups(middle)
    if ready is None:
        answers = map(finish, middle)
    else:
        if len(ready) == 1:
            return (finish(middle[0]),) * n
        # Both iterators use insertion order. Only existing values change.
        ready.update(zip(ready, map(finish, ready)))
        if raw is None:
            return _gather(ready, middle, ready_cycle)
        if ready_cycle:
            from itertools import cycle
            answers = cycle(ready.values())
        else:
            answers = map(ready.__getitem__, middle)

    if raw is None:
        return tuple(answers)
    # Compose the two maps before expanding to the original positions.
    raw.update(zip(raw, answers))
    return _gather(raw, items, raw_cycle)
