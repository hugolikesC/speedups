"""Stream both stages into one output tuple, grouping only on evidence."""


def _answers(prepare, finish, source):
    prepared = map(prepare, source)
    n = len(source)
    if n < 32:
        return map(finish, prepared)

    from itertools import chain, islice
    width = int((2 * n) ** 0.5)
    head = tuple(islice(prepared, width))
    values = chain(head, prepared)
    if len(set(head)) + 1 >= width:
        return map(finish, values)

    from functools import cache
    # Keep the supplied callable opaque to the decorator.
    def complete(value):
        return finish(value)

    return map(cache(complete), values)


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    first = items[0]
    if first == items[-1] and first == items[n // 2] and items.count(first) == n:
        return (finish(prepare(first)),) * n

    # Sample adjacent pairs across the batch without calling either function.
    step = int((2 * n) ** 0.5)
    sample = items[::step] + items[1::step]
    if len(set(sample)) + 1 < len(sample):
        by_item = dict.fromkeys(items)
        if 8 * len(by_item) <= 7 * n:
            # Both iterators follow insertion order. Only the values change.
            by_item.update(zip(by_item, _answers(prepare, finish, by_item)))
            return tuple(map(by_item.__getitem__, items))
        del by_item
    return tuple(_answers(prepare, finish, items))
