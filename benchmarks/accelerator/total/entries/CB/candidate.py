"""Look for repeated keys at block boundaries and at both ends."""


def _stage(rows, evaluate, stagger):
    n = len(rows)
    if n < 2:
        return evaluate(rows)
    if n < 64:
        sample = rows
    else:
        width = int(n ** 0.5)
        first = width + (width // 2 if stagger else 0)
        sample = rows[:width] + rows[first:-width:width] + rows[-width:]

    keys = dict.fromkeys(sample)
    if len(keys) == len(sample):
        return evaluate(rows)
    if len(keys) == 1 and (len(sample) == n or rows.count(rows[0]) == n):
        return evaluate(rows[:1]) * n

    from operator import itemgetter

    if len(sample) < n and 4 * len(keys) <= len(sample):
        # The sampled keys might cover the whole batch. Only the gather
        # can trigger a retry, and the retry evaluates just the missing keys.
        keys.update(zip(keys, evaluate(keys)))
        gather = itemgetter(*rows)
        try:
            return gather(keys)
        except KeyError:
            pass
        missing = dict.fromkeys(rows)
        for key in keys:
            del missing[key]
        keys.update(zip(missing, evaluate(missing)))
        return gather(keys)

    # A long cycle may cause just one collision in the sample.
    if len(sample) < n:
        keys = dict.fromkeys(rows)
    if 8 * len(keys) > 7 * n:
        del keys
        return evaluate(rows)
    keys.update(zip(keys, evaluate(keys)))
    return itemgetter(*rows)(keys)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    def finish_all(keys):
        return tuple(map(finish, keys))

    def prepare_all(keys):
        middle = tuple(map(prepare, keys))
        return _stage(middle, finish_all, True)

    return _stage(items, prepare_all, False)
