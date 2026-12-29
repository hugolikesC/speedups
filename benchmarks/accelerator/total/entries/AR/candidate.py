"""Screen every possible repeat distance before building a full key table."""


def _plan(keys):
    size = len(keys)
    if size < 2:
        return keys, False

    # Every positive gap occurs between a prefix position and a later sample.
    step = int(size ** 0.5)
    sample = keys[:step] + keys[step:-1:step] + keys[-1:]
    distinct = len(set(sample))
    if distinct == len(sample):
        return keys, False
    if distinct == 1 and keys.count(keys[0]) == size:
        return keys[:1], False

    # Even a short repeated suffix can save work. Require at least one
    # stride of overlap and verify all of it before dropping any keys.
    try:
        period = keys.index(keys[0], 1, size - step + 1)
    except ValueError:
        period = 0
    if (period > 1 and keys[:step] == keys[period:period + step]
            and keys[:-period] == keys[period:]):
        return keys[:period], False

    unique = dict.fromkeys(keys)
    if 4 * len(unique) > 3 * size:
        return keys, False
    return unique, True


def _expand(keys, work, grouped, values):
    if grouped:
        # Only replace values. Insertion order is the order of evaluation.
        work.update(zip(work, values))
        return map(work.__getitem__, keys)
    if len(work) == len(keys):
        return values
    copies, tail = divmod(len(keys), len(work))
    cycle = tuple(values)
    return cycle * copies + cycle[:tail]


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    raw, grouped = _plan(items)
    prepared = tuple(map(prepare, raw))
    middle, shared = _plan(prepared)
    values = _expand(prepared, middle, shared, map(finish, middle))
    return tuple(_expand(items, raw, grouped, values))
