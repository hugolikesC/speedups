"""Use a spread of actual keys to seed a one-lookup projection."""


def _project(values, resolve):
    size = len(values)
    if size < 2:
        return resolve(values)

    # A dense start plus coprime strides reduces alignment with repeated blocks.
    if size <= 16:
        sample = values
    else:
        step = 1 << ((size.bit_length() - 1) // 2)
        middle = size // 2
        sample = values[:step] + values[step:middle:step] + values[middle::step - 1]
    table = dict.fromkeys(sample)
    if len(table) == len(sample):
        return resolve(values)
    if len(table) == 1 and values.count(values[0]) == size:
        return resolve(values[:1]) * size

    # A diverse sample makes it less likely that every key has appeared.
    if len(table) * 2 > len(sample) and size > 16:
        table = dict.fromkeys(values)
        if len(table) * 8 > 7 * size:
            return resolve(values)

    keys = tuple(table)
    table.update(zip(keys, resolve(keys)))
    try:
        return tuple(map(table.__getitem__, values))
    except KeyError:
        pass

    # Only lookups were attempted. Resolve each missing key exactly once.
    unseen = dict.fromkeys(values)
    for key in keys:
        del unseen[key]
    extra = tuple(unseen)
    del unseen
    table.update(zip(extra, resolve(extra)))
    return tuple(map(table.__getitem__, values))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n <= 4:
        return tuple(map(finish, map(prepare, items)))

    def complete(keys):
        return tuple(map(finish, keys))

    def convert(keys):
        middle = tuple(map(prepare, keys))
        return _project(middle, complete)

    return _project(items, convert)
