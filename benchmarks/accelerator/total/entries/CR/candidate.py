"""Choose reuse independently by stage and by region of the batch."""


def _share(keys, transform):
    size = len(keys)
    if keys[0] == keys[-1] and keys.count(keys[0]) == size:
        return tuple(transform(keys[:1])) * size

    # Confirm whole repeated sequences before reducing the dictionary work.
    while len(keys) % 2 == 0:
        mid = len(keys) // 2
        if keys[0] != keys[mid] or keys[mid - 1] != keys[-1]:
            break
        half = keys[:mid]
        if half != keys[mid:]:
            break
        keys = half

    table = dict.fromkeys(keys)
    # Avoid filling and scattering a table with very few actual repeats.
    if len(keys) - len(table) <= len(keys) // 16:
        del table
        results = transform(keys)
    else:
        table.update(zip(table, transform(table)))
        results = map(table.__getitem__, keys)
    if len(keys) != size:
        return tuple(results) * (size // len(keys))
    return results


def _plan(keys, transform):
    n = len(keys)
    if n < 2:
        return transform(keys)
    if n <= 48:
        return _share(keys, transform)

    # Opposite parities keep the two staggered sample grids disjoint.
    mid = n // 2
    step = 1 << (n.bit_length() // 2 - 1)
    front = keys[:mid:step] + keys[1:mid:step + 2]
    back = keys[mid:-2:step + 2] + keys[mid + 1:-2:step] + keys[-2:]
    a, b = set(front), set(back)
    left = len(a) < len(front)
    right = len(b) < len(back)
    if (left and right) or not a.isdisjoint(b):
        return _share(keys, transform)
    if not left and not right:
        return transform(keys)

    from itertools import chain
    if left:
        return chain(_share(keys[:mid], transform), transform(keys[mid:]))
    return chain(transform(keys[:mid]), _share(keys[mid:], transform))


def run(prepare, finish, items):
    if len(items) < 2:
        return tuple(map(finish, map(prepare, items)))

    def finish_all(values):
        return map(finish, values)

    def complete(raw):
        return _plan(list(map(prepare, raw)), finish_all)

    return tuple(_plan(items, complete))
