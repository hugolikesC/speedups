"""Gate each table independently and stream finished values into the reply."""


def _shared(finish, values, n):
    from itertools import islice

    memo = {}
    get = memo.get
    absent = object()
    for _ in range(0, n, 512):
        before = len(memo)
        for key in islice(values, 512):
            result = get(key, absent)
            if result is absent:
                memo[key] = result = finish(key)
            yield result
        if len(memo) - before > 448:
            memo.clear()
            yield from map(finish, values)
            return


def _project(prepare, finish, keys):
    pending = map(prepare, keys)
    n = len(keys)
    if n < 32:
        return map(finish, pending)

    from itertools import chain, islice

    # Consume a bounded prefix once. Keep the rest lazy even for large values.
    width = min(192, 2 << (n.bit_length() // 2))
    head = tuple(islice(pending, width))
    first = head[0]
    if first == head[-1] and head.count(first) == len(head):
        result = finish(first)
        tail = (result if x == first else finish(x) for x in pending)
        return chain((result,) * len(head), tail)

    if len(set(head)) + 1 >= len(head):
        return chain(map(finish, head), map(finish, pending))
    return _shared(finish, chain(head, pending), n)


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    # A dense prefix and spread-out positions can see different repetition.
    width = min(96, 1 << (n.bit_length() // 2))
    sample = items[:width] + items[width::max(width, n // width)]
    if len(set(sample)) + 1 >= len(sample):
        return tuple(_project(prepare, finish, items))

    by_item = dict.fromkeys(items)
    if len(by_item) * 8 > 7 * n:
        del by_item
        return tuple(_project(prepare, finish, items))
    by_item.update(zip(by_item, _project(prepare, finish, by_item)))
    return tuple(map(by_item.__getitem__, items))
