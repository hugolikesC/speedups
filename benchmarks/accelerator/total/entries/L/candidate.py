"""Sample two homogeneous key streams independently on each invocation."""


def _reuse(values):
    stride = int(len(values) ** 0.5)
    probe = values[:8] + values[8::stride]
    seen = set(probe)
    distinct = len(seen)
    if len(probe) - distinct < 3:
        return False

    # A stride may hit just one recurring field of a regular record.
    adjacent = values[9::stride]
    seen.update(adjacent)
    return distinct + len(adjacent) - len(seen) >= 2


def _constant(values):
    first = values[0]
    return first == values[-1] and values.count(first) == len(values)


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if n == 1 or _constant(items):
        return (finish(prepare(items[0])),) * n
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    # Collapse repeated inputs first, preserving the order of representatives.
    grouped = dict.fromkeys(items) if _reuse(items) else None
    keys = tuple(map(prepare, items if grouped is None else grouped))
    if _constant(keys):
        return (finish(keys[0]),) * n

    if len(keys) >= 64 and _reuse(keys):
        from functools import cache

        # Keep wrapper metadata handling away from the supplied callable.
        post = cache(lambda key: finish(key))
    else:
        post = finish
    answers = map(post, keys)
    if grouped is None:
        return tuple(answers)

    # Only values change. The key set and iteration order stay fixed.
    grouped.update(zip(grouped, answers))
    return tuple(map(grouped.get, items))
