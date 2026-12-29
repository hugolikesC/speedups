"""Direct evaluation for short inputs, bulk lookup for repeated keys."""


def _gather(keys, table):
    if len(keys) >= 8192:
        from operator import itemgetter
        return itemgetter(*keys)(table)
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 3:
        if not n:
            return ()
        first = prepare(items[0])
        answer = finish(first)
        if n == 1:
            return (answer,)
        if items[0] == items[1]:
            return answer, answer
        second = prepare(items[1])
        return answer, answer if first == second else finish(second)

    if items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    # A small prefix nominates a table. Require a quarter of keys saved.
    raw = None
    head = items[:16 + n // 32]
    if len(set(head)) + 1 < len(head):
        raw = dict.fromkeys(items)
        if 4 * len(raw) > 3 * n:
            raw = None

    keys = items if raw is None else raw
    size = len(keys)
    stream = map(prepare, keys)
    width = 16 + size // 32
    if size < 512:
        values = tuple(stream)
        head = values[:width]
    else:
        from itertools import chain, islice
        head = tuple(islice(stream, width))
        values = chain(head, stream)

    # The prepared prefix forms part of the answer, even on the direct path.
    middle = None
    if size <= width or len(set(head)) + 1 < len(head):
        values = tuple(values)
        middle = dict.fromkeys(values)
        if len(middle) == 1:
            return (finish(values[0]),) * n
        if 4 * len(middle) > 3 * size:
            middle = None

    if middle is not None:
        middle.update(zip(middle, map(finish, middle)))
        if raw is None:
            return _gather(values, middle)
        answers = map(middle.__getitem__, values)
    else:
        answers = map(finish, values)
        if raw is None:
            return tuple(answers)

    raw.update(zip(raw, answers))
    return _gather(items, raw)
