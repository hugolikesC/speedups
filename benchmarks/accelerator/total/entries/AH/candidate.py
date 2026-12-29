"""Choose adjacent or scattered reuse independently at each stage."""


def _mode(sample):
    distinct = len(set(sample))
    if distinct == len(sample):
        return "map"
    runs = 1 + sum(a != b for a, b in zip(sample, sample[1:]))
    return "runs" if 4 * runs <= len(sample) and runs <= 2 * distinct else "table"


def _runs(prepare, finish, items):
    # None is outside both key domains and is a valid answer.
    previous = last_key = answer = None
    output = []
    for item in items:
        if item != previous:
            previous = item
            key = item if prepare is None else prepare(item)
            if key != last_key:
                last_key = key
                answer = finish(key)
        output.append(answer)
    return tuple(output)


def _restore(items, table, answers):
    # Replacing existing values preserves the iteration order of the keys.
    table.update(zip(table, answers))
    return tuple(map(table.__getitem__, items))


def _prepared(prepare, finish, source):
    n = len(source)
    width = max(16, int(n ** 0.5))
    if n <= 2 * width:
        keys = tuple(map(prepare, source))
        mode = _mode(keys)
    else:
        from itertools import chain, islice
        left = tuple(map(prepare, source[:width]))
        right = tuple(map(prepare, source[-width:]))
        mode = _mode(left + right)
        # Keep these answers and prepare only the unsampled middle lazily.
        middle = islice(source, width, n - width)
        keys = chain(left, map(prepare, middle), right)
    if mode == "map":
        return tuple(map(finish, keys))
    if mode == "runs":
        return _runs(None, finish, keys)
    keys = tuple(keys)
    table = dict.fromkeys(keys)
    return _restore(keys, table, map(finish, table))


def run(prepare, finish, items):
    n = len(items)
    if n and items[0] == items[n // 2] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    width = max(16, int(n ** 0.5))
    sample = items if n <= 2 * width else items[:width] + items[-width:]
    mode = _mode(sample)
    if mode == "map":
        return _prepared(prepare, finish, items)
    if mode == "runs":
        return _runs(prepare, finish, items)
    table = dict.fromkeys(items)
    return _restore(items, table, _prepared(prepare, finish, tuple(table)))
