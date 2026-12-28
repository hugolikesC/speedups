"""Bounded first-batch map with a short path for repeated sequences."""


def _mapped(function, keys):
    values = tuple(map(function, keys))
    # map treats a callback's StopIteration as an early end of input.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, part, table, itemgetter, filterfalse):
    n = len(part)
    if len(table) + n > 4096:
        table.clear()

    # A counter may wrap regularly. Confirm every offset before folding.
    try:
        width = part.index(part[0], 1, n // 2 + 1)
    except ValueError:
        width = n
    if width < n and (part[-1] != part[-1 - width] or part[width:] != part[:-width]):
        width = n

    if width == 1:
        key = part[0]
        if key not in table:
            table[key] = _mapped(function, (key,))[0]
        return (table[key],) * n

    keys = part[:width]
    gather = values = None
    if table:
        gather = itemgetter(*keys)
        try:
            values = gather(table)
        except KeyError:
            pass

    if values is None:
        if width == n and n >= 64:
            sample = keys[::n // 32]
            if len(set(sample)) == len(sample):
                return _mapped(function, keys)
        missing = dict.fromkeys(keys)
        if table:
            missing = tuple(filterfalse(table.__contains__, missing))
        table.update(zip(missing, _mapped(function, missing)))
        if gather is None:
            gather = itemgetter(*keys)
        values = gather(table)

    if width == n:
        return values
    copies, tail = divmod(n, width)
    return values * copies + values[:tail]


def run(function, items):
    if len(items) < 32:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)

    from itertools import chain, filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _mapped(function, items)
    table = {}
    if len(items) <= 2048:
        return _block(function, items, table, itemgetter, filterfalse)
    blocks = (_block(function, items[i:i + 2048], table, itemgetter, filterfalse)
              for i in range(0, len(items), 2048))
    return tuple(chain.from_iterable(blocks))
