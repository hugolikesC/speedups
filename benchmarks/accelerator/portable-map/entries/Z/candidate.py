"""First-batch map with independent block decisions and ordered bulk lookup."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, block, previous, itemgetter):
    n = len(block)
    fetch = None
    if previous and block[0] in previous and block[-1] in previous:
        if n == 1:
            return (previous[block[0]],), previous
        fetch = itemgetter(*block)
        try:
            return fetch(previous), previous
        except KeyError:
            pass  # No callback has been called during the lookup.

    if n < 64:
        return _direct(function, block), {}
    if block[0] == block[-1] and block.count(block[0]) == n:
        return _direct(function, block[:1]) * n, {}

    mid = n // 2
    sample = block[:16] + block[mid:mid + 16] + block[-16:]
    if len(set(sample)) == 48 and block.count(block[-1]) == 1:
        return _direct(function, block), {}

    table = dict.fromkeys(block)
    width = len(table)
    if width * 4 > n * 3 and not previous:
        return _direct(function, block), {}
    try:
        for x in table:
            table[x] = previous[x] if x in previous else function(x)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc

    # A period of width distinct keys must contain each key exactly once.
    if 2 * width <= n and block[width] == block[0] and block[width:] == block[:-width]:
        cycle = tuple(table.values())
        copies, tail = divmod(n, width)
        return cycle * copies + cycle[:tail], table
    if fetch is None:
        fetch = itemgetter(*block)
    return fetch(table), table


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    from itertools import repeat
    from operator import is_, itemgetter
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    if n <= 2048:
        return _block(function, items, {}, itemgetter)[0]
    out = []
    prior = ()
    table = {}
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if block != prior:
            values, table = _block(function, block, table, itemgetter)
            prior = block
        out.extend(values)
    return tuple(out)
