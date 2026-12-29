"""Detect distant copies before sharing work at either stage."""


def _tile(block, n):
    copies, tail = divmod(n, len(block))
    return block * copies + block[:tail]


def _plan(keys):
    """Return zero for direct evaluation, a verified period or -1 for a table."""
    n = len(keys)
    if n < 32:
        return 0
    q = 1 << ((n.bit_length() - 1) // 2)
    stop = 2 * q
    sample = keys[:stop] + keys[stop::q]
    if len(sample) - len(set(sample)) < 2:
        return 0

    # The first recurrence suggests a period. Verify every position.
    try:
        p = keys.index(keys[0], 1, n // 2 + 1)
    except ValueError:
        return -1
    if keys[-1] != keys[-1 - p]:
        return -1
    if p == 1:
        return 1 if keys.count(keys[0]) == n else -1
    return p if keys == _tile(keys[:p], n) else -1


def _process(prepare, finish, inputs):
    if len(inputs) < 32:
        return tuple(map(finish, map(prepare, inputs)))
    keys = tuple(map(prepare, inputs))
    plan = _plan(keys)
    if plan == 0:
        return tuple(map(finish, keys))
    if plan > 0:
        return _tile(tuple(map(finish, keys[:plan])), len(keys))

    from functools import cache

    # Copy wrapper metadata from a local function, leaving the callback opaque.
    memo = cache(lambda key: finish(key))
    return tuple(map(memo, keys))


def run(prepare, finish, items):
    plan = _plan(items)
    if plan == 0:
        return _process(prepare, finish, items)
    if plan > 0:
        return _tile(_process(prepare, finish, items[:plan]), len(items))

    answers = dict.fromkeys(items)
    results = _process(prepare, finish, answers)
    answers.update(zip(answers, results))
    return tuple(map(answers.__getitem__, items))
