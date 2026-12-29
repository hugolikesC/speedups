"""Share complete requests, adjacent runs or scattered prepared values."""


def _scatter(operation, keys, sample, width):
    # When few keys appear, try those alone before indexing the full batch.
    if 4 * len(sample) > width:
        sample = dict.fromkeys(keys)
    table = dict(zip(sample, map(operation, sample)))
    try:
        return tuple(map(table.__getitem__, keys))
    except KeyError:
        # Only dictionary reads over plain keys occur in the try block.
        missing = dict.fromkeys(keys)
        for key in table:
            del missing[key]
        table.update(zip(missing, map(operation, missing)))
        return tuple(map(table.__getitem__, keys))


def _runs(keys, finish, size):
    from itertools import groupby

    saved = {}
    output = []
    # groupby remembers the last key as it reads the preparation stream.
    for key, group in groupby(keys):
        count = len(list(group))
        if count == size:
            return (finish(key),) * size
        if key not in saved:
            saved[key] = finish(key)
        output.extend([saved[key]] * count)
    return tuple(output)


def run(prepare, finish, items):
    n = len(items)
    if n and items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    from itertools import chain, islice

    side = int(n ** 0.5)
    edges = items[:side] + items[-side:]
    width = len(edges)
    sample = dict.fromkeys(edges)
    if 8 * len(sample) <= 7 * width:
        saved = {}

        def both(item):
            key = prepare(item)
            if key not in saved:
                saved[key] = finish(key)
            return saved[key]

        return _scatter(both, items, sample, width)

    # Reassemble the edges around the untouched interior without re-preparing them.
    ends = tuple(map(prepare, edges))
    middle = map(prepare, islice(items, side, n - side))
    keys = chain(ends[:side], middle, ends[side:])
    sample = dict.fromkeys(ends)
    if width - len(sample) < 2:
        return tuple(map(finish, keys))
    if 8 * len(sample) <= width:
        changes = sum(x != y for x, y in zip(ends, ends[1:]))
        if 8 * (changes + 1) <= width:
            return _runs(keys, finish, n)
    return _scatter(finish, tuple(keys), sample, width)
