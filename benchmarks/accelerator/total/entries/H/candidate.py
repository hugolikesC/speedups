"""Probe near and far equalities, then verify a period or group by value."""


def _constant(keys):
    n = len(keys)
    x = keys[0]
    return x == keys[-1] == keys[1] == keys[n // 2] and keys.count(x) == n


def _plan(keys):
    n = len(keys)
    if n < 64:
        return keys, None
    width = int(n ** 0.5)
    # A prefix and a grid witness every spacing up through n - width.
    probe = keys[:width] + keys[width::width]
    if len(probe) - len(set(probe)) < 2:
        return keys, None

    # Try one period. Only a successful reconstruction permits a shortcut.
    try:
        p = keys.index(keys[0], 1, n // 2 + 1)
    except ValueError:
        p = 0
    mid = n // 2
    if p > 1 and keys[-1] == keys[(n - 1) % p] and keys[mid] == keys[mid % p]:
        block = keys[:p]
        copies, tail = divmod(n, p)

        def repeat(results):
            part = tuple(results)
            return part * copies + part[:tail]

        if repeat(block) == keys:
            return block, repeat

    table = dict.fromkeys(keys)
    if 3 * len(table) > 2 * n:
        return keys, None

    def gather(results):
        # Only values change, so the key order stays fixed during the update.
        table.update(zip(table, results))
        return map(table.__getitem__, keys)

    return table, gather


def run(prepare, finish, items):
    n = len(items)
    if n < 2:
        return (finish(prepare(items[0])),) if n else ()
    if _constant(items):
        return (finish(prepare(items[0])),) * n
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    raw, restore = _plan(items)
    prepared = tuple(map(prepare, raw))
    # Nonconstant inputs leave at least two representatives. A common
    # intermediate bypasses both expansions even if the raw order was complex.
    if _constant(prepared):
        return (finish(prepared[0]),) * n
    reduced, expand = _plan(prepared)
    answers = map(finish, reduced)
    if expand is not None:
        answers = expand(answers)
    if restore is not None:
        answers = restore(answers)
    return tuple(answers)
