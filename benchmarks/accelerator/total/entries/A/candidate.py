"""Selective grouping with a sample that covers every possible lag."""


def _group(keys, evaluate):
    n = len(keys)
    if n == 1:
        return evaluate(keys)
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        return evaluate(keys[:1]) * n

    # Lags below step occur inside the prefix. For a longer lag d, take
    # the smallest sampled suffix index j >= d. Then j-d is in the prefix.
    step = 1 << ((n.bit_length() - 1) // 2)
    sample = keys[:step] + keys[:step - 1:-step]
    table = dict.fromkeys(sample)
    if len(table) == len(sample):
        return evaluate(keys)

    # If the sample is diverse, collect all distinct keys before evaluating.
    # On dense repeats, try the small dictionary alone first.
    if 6 * len(table) > len(sample):
        table = dict.fromkeys(keys)
    unique = tuple(table)
    table.update(zip(unique, evaluate(unique)))
    try:
        return tuple(map(table.__getitem__, keys))
    except KeyError:
        pass

    # The two calls to evaluate receive disjoint sets of real keys.
    missing = dict.fromkeys(keys)
    for key in table:
        del missing[key]
    rest = tuple(missing)
    table.update(zip(rest, evaluate(rest)))
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))

    def complete(values):
        return tuple(map(finish, values))

    def process(raw):
        return _group(tuple(map(prepare, raw)), complete)

    return _group(items, process)
