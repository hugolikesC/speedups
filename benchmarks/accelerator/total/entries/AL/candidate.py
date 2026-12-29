"""Select raw or prepared grouping from bounded samples."""


def _answers(prepare, finish, rows):
    n = len(rows)
    values = map(prepare, rows)
    if n < 64:
        return map(finish, values)

    width = min(256, max(16, n // 8))
    if n <= 512:
        values = tuple(values)
        head = values[:width]
    else:
        from itertools import chain, islice
        head = tuple(islice(values, width))
        values = chain(head, values)
    distinct = len(set(head))
    if 4 * distinct > 3 * len(head):
        return map(finish, values)

    # A misleading prefix need not force filling a nearly unique table.
    keys = tuple(values)
    if distinct == 1 and keys[-1] == head[0] and keys.count(head[0]) == n:
        return (finish(head[0]),) * n
    table = dict.fromkeys(keys)
    if 4 * len(table) > 3 * n:
        return map(finish, keys)
    for key in table:
        table[key] = finish(key)
    return map(table.get, keys)


def run(prepare, finish, items):
    n = len(items)
    if n <= 2:
        if not n:
            return ()
        first = finish(prepare(items[0]))
        if n == 1:
            return (first,)
        return (first, first if items[0] == items[1] else finish(prepare(items[1])))

    if items[0] == items[1] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    # Pair a contiguous sample with a spread of later positions.
    width = min(128, max(8, n // 16))
    probe = items[:width] + items[width::n // width]
    if 4 * len(set(probe)) <= 3 * len(probe):
        rows = dict.fromkeys(items)
        if 4 * len(rows) <= 3 * n:
            table = dict(zip(rows, _answers(prepare, finish, rows)))
            return tuple(map(table.get, items))
        del rows
    return tuple(_answers(prepare, finish, items))
