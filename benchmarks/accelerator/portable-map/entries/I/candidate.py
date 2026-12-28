"""First-batch map with bounded block replay and exact value lookup."""


def _direct(function, xs):
    ys = tuple(map(function, xs))
    # An escaping StopIteration can look like normal exhaustion of map.
    if len(ys) != len(xs):
        raise RuntimeError("callback raised StopIteration")
    return ys


def _lookup(function, xs, table):
    if xs[0] in table:
        try:
            return tuple(map(table.__getitem__, xs))
        except KeyError:
            pass
    if len(table) + len(xs) > 1536:
        table.clear()
    missing = dict.fromkeys(xs)
    if table:
        missing = [x for x in missing if x not in table]
    table.update(zip(missing, _direct(function, missing)))
    return tuple(map(table.__getitem__, xs))


def _block(function, xs, table, history):
    n = len(xs)
    width = n
    copies = xs.count(xs[0])
    if copies == n:
        width = 1
    elif copies > 1:
        p = xs.index(xs[0], 1)
        if p * 2 <= n and xs[p:] == xs[:-p]:
            width = p
    elif xs[0] not in table and xs[n // 2] not in table and xs.count(xs[n // 2]) == 1:
        # A cycle longer than one block can cross into the previous one.
        if not history or xs[-1] not in history[-1][0]:
            return _direct(function, xs)
        if len(table) > 512:
            table.clear()
        table.update(zip(*history[-1]))

    ys = _lookup(function, xs[:width], table)
    if width == n:
        return ys
    full, tail = divmod(n, width)
    return ys * full + ys[:tail]


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if not (kind is int or kind is str or kind is bytes):
        return _direct(function, items)
    if not all(type(x) is kind for x in items):
        return _direct(function, items)
    if n <= 512:
        return _block(function, items, {}, ())

    table, history, output = {}, [], []
    for start in range(0, n, 512):
        xs = items[start:start + 512]
        for block, values in history:
            if xs == block[:len(xs)]:
                ys = values[:len(xs)]
                break
        else:
            ys = _block(function, xs, table, history)
            if len(history) == 4:
                history.pop(0)
            history.append((xs, ys))
        output.extend(ys)
    return tuple(output)
