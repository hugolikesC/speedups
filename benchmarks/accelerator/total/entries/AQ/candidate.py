"""Sample complete values at each stage, keeping the direct path lazy."""


def _reuse(batch, keys, sample):
    from itertools import groupby

    # A few long runs can share one lookup per run, including on expansion.
    if 12 * sum(1 for _ in groupby(sample)) <= len(sample):
        runs = [(key, len(list(group))) for key, group in groupby(keys)]
        table = dict.fromkeys(key for key, _ in runs)
    else:
        runs = None
        keys = tuple(keys)
        table = dict.fromkeys(keys)
        if len(table) == len(keys):
            return tuple(batch(keys))

    unique = tuple(table)
    table.update(zip(unique, batch(unique)))
    if runs is None:
        return tuple(map(table.__getitem__, keys))
    result = []
    for key, size in runs:
        result.extend([table[key]] * size)
    return tuple(result)


def _prepared(prepare, finish, keys):
    n = len(keys)
    if n < 16:
        return tuple(map(finish, map(prepare, keys)))

    if n <= 64:
        sample = values = tuple(map(prepare, keys))
        needed = n // 4
    else:
        from itertools import chain, islice

        # The shared iterator skips both windows as the gaps are consumed.
        width = int(n ** 0.5)
        split = n // 2
        left = tuple(map(prepare, keys[:width]))
        right = tuple(map(prepare, keys[split:split + width]))
        source = iter(keys)
        gap = map(prepare, islice(source, width, split))
        tail = map(prepare, islice(source, width, None))
        values = chain(left, gap, right, tail)
        sample = left + right
        needed = 3
    if len(sample) - len(set(sample)) < needed:
        return tuple(map(finish, values))
    return _reuse(lambda batch: map(finish, batch), values, sample)


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    width = int(n ** 0.5)
    # Check both adjacent items and widely separated keys.
    probe = items[:width] + items[width::n // width]
    count = len(set(probe))
    if len(probe) - count < 3:
        return _prepared(prepare, finish, items)
    if count == 1 and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    sample = items[:width] + items[n // 2:n // 2 + width]
    return _reuse(lambda batch: _prepared(prepare, finish, batch), items, sample)
