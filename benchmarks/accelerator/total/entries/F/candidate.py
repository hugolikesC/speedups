"""Route two pure stages by observed repetition in each half of their keys."""


def _apply(keys, step, tail, share):
    table = dict.fromkeys(keys) if share else None
    if table and 4 * len(table) > 3 * len(keys):
        table = None
    values = map(step, table or keys)
    if tail is not None:
        values = _route(tuple(values), tail, None)
    if table:
        table.update(zip(table, values))
        return tuple(map(table.__getitem__, keys))
    return tuple(values)


def _route(keys, step, tail):
    n = len(keys)
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        value = step(keys[0])
        return (value if tail is None else tail(value),) * n
    if n < 32:
        values = map(step, keys)
        return tuple(values if tail is None else map(tail, values))

    mid = n // 2
    if n % 2 == 0 and keys[0] == keys[mid] and keys[:mid] == keys[mid:]:
        return _route(keys[:mid], step, tail) * 2

    if n < 128:
        probe = keys[:8] + keys[8:-8:4] + keys[-8:]
        return _apply(keys, step, tail, len(probe) - len(set(probe)) >= 2)

    # A contiguous edge and a spaced sample from each half.
    width = int(mid ** 0.5)
    left = keys[:width] + keys[width:mid:width]
    right = keys[mid:-width:width] + keys[-width:]
    seen = set(left)
    before = len(seen)
    seen.update(right)
    early = len(left) - before
    late = len(right) - (len(seen) - before)
    if early < 2 and late < 2:
        return _apply(keys, step, tail, False)

    # Revisit only a repetitive side. Two or more sampled keys shared
    # across the split justify considering one common table instead.
    if early < 2:
        local = len(right) - len(set(right))
        if late - local < 2:
            return (_apply(keys[:mid], step, tail, False)
                    + _route(keys[mid:], step, tail))
    elif late < 2:
        return (_route(keys[:mid], step, tail)
                + _apply(keys[mid:], step, tail, False))
    return _apply(keys, step, tail, True)


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))
    return _route(items, prepare, finish)
