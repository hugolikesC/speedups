"""One-lookup gathering for repeated inputs or repeated intermediate values."""


def _gather(keys, compute):
    # A small vocabulary may already be complete. Only lookup runs in try.
    table = dict.fromkeys(keys[:64])
    if len(table) > 32:
        table = dict.fromkeys(keys)
    for key in table:
        table[key] = compute(key)
    try:
        return tuple(map(table.__getitem__, keys))
    except KeyError:
        pending = dict.fromkeys(keys)
        for key in table:
            del pending[key]
    for key in pending:
        table[key] = compute(key)
    return tuple(map(table.get, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 2:
        return (finish(prepare(items[0])),) if n else ()
    if n == 2:
        a, b = items
        if a == b:
            return (finish(prepare(a)),) * 2
        x, y = prepare(a), prepare(b)
        first = finish(x)
        return (first, first if x == y else finish(y))

    # Prefer skipping both calls. If inputs look distinct, try prepared keys.
    keys = items
    for raw in (True, False):
        count = keys.count(keys[0])
        if count == n:
            return (finish(prepare(keys[0]) if raw else keys[0]),) * n
        if count > 1:
            break
        if n >= 128:
            sample = keys[::(n + 31) // 32]
            if len(set(sample)) < len(sample):
                break
        if not raw:
            return tuple(map(finish, keys))
        keys = tuple(map(prepare, items))

    if n <= 64:
        positions, out = {}, []
        for pos, key in enumerate(keys):
            prior = positions.setdefault(key, pos)
            if prior == pos:
                out.append(finish(prepare(key) if raw else key))
            else:
                out.append(out[prior])
        return tuple(out)

    if not raw:
        return _gather(keys, finish)

    done, absent = {}, object()

    def compute(item):
        value = prepare(item)
        answer = done.get(value, absent)
        if answer is absent:
            done[value] = answer = finish(value)
        return answer

    return _gather(keys, compute)
