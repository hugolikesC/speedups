"""Use a small set of representatives to try one lookup per position."""


def _complete(keys, table, compute):
    extra = dict.fromkeys(keys)
    for known in table:
        extra.pop(known, None)
    if extra:
        table.update(zip(extra, compute(extra)))
    return tuple(map(table.__getitem__, keys))


def _project(keys, compute):
    n = len(keys)
    if n <= 1:
        return compute(keys)
    first = keys[0]
    if first == keys[-1] and keys.count(first) == n:
        return compute(keys[:1]) * n

    # Include adjacent entries at both ends and spread the rest across the job.
    if n <= 32:
        sample = keys
    else:
        stride = 1 + (1 << ((n.bit_length() - 3) // 2))
        sample = keys[:8] + keys[8:-8:stride] + keys[-8:]

    table = dict.fromkeys(sample)
    if len(table) == len(sample):
        return compute(keys)
    if len(sample) < n and 5 * len(table) > len(sample):
        # A diverse sample probably omits keys. Collect them before computing.
        table = dict.fromkeys(keys)

    table.update(zip(table, compute(table)))
    try:
        return tuple(map(table.__getitem__, keys))
    except KeyError:
        # Only the lookup above can fail here. Never redo a sampled key.
        return _complete(keys, table, compute)


def run(prepare, finish, items):
    if len(items) <= 8:
        return tuple(map(finish, map(prepare, items)))

    def finish_batch(values):
        return tuple(map(finish, values))

    prior = None

    def resolve(raw):
        nonlocal prior
        values = tuple(map(prepare, raw))
        if prior is not None:
            # A rare new raw key can still have a known prepared value.
            return _complete(values, dict(zip(*prior)), finish_batch)
        answers = _project(values, finish_batch)
        prior = values, answers
        return answers

    return _project(items, resolve)
