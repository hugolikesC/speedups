"""Choose independently whether to group input records and prepared values."""


def _width(size):
    # Round the square root up to a power of two.
    return 1 << (((size - 1).bit_length() + 1) // 2)


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    # A spread of raw positions can detect repetition after a distinct prefix.
    probe = items[::n // _width(n)]
    index = None
    if len(set(probe)) + 2 <= len(probe):
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (finish(prepare(items[0])),) * n
        index = dict.fromkeys(items)
        if len(index) * 4 > 3 * n:
            index = None

    from itertools import chain, islice
    records = items if index is None else index
    size = len(records)
    stream = map(prepare, records)
    head = tuple(islice(stream, max(16, _width(size))))
    keys = chain(head, stream)
    if len(set(head)) + 2 <= len(head):
        keys = tuple(keys)
        if keys[0] == keys[-1] and keys.count(keys[0]) == size:
            return (finish(keys[0]),) * n
        table = dict.fromkeys(keys)
        if len(table) * 4 <= 3 * size:
            # Fill existing entries without changing dictionary iteration order.
            table.update(zip(table, map(finish, table)))
            results = map(table.__getitem__, keys)
        else:
            del table
            results = map(finish, keys)
    else:
        results = map(finish, keys)

    if index is None:
        return tuple(results)
    # Replacing the values leaves the original key order intact.
    index.update(zip(index, results))
    return tuple(map(index.__getitem__, items))
