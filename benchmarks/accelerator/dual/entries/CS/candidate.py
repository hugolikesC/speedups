"""Ordered, bounded reuse for a pair of pure transformations."""


def _complete(values, expected):
    # A callback's StopIteration ends map early. Check before pulling again.
    if len(values) != expected:
        raise RuntimeError("callback raised StopIteration")
    return values


def _repeated_inputs(items):
    from itertools import repeat
    from operator import is_

    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    step = max(2, len(items) // 24)
    sample = items[::step] + items[1::step]
    if not all(map(is_, repeat(kind), map(type, sample))):
        return False
    if len(set(sample)) == len(sample):
        return False
    # Only a complete type check authorizes an unguarded input lookup.
    return all(map(is_, repeat(kind), map(type, items)))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return _complete(tuple(map(finish, map(prepare, items))), n)

    repeated = _repeated_inputs(items)
    if repeated and items[0] == items[-1] and items.count(items[0]) == n:
        first = tuple(map(finish, map(prepare, items[:1])))
        return _complete(first, 1) * n

    from functools import lru_cache
    from itertools import islice

    memoize = lru_cache(maxsize=4096)

    def finish_key(*key):
        return finish(key[-1])

    lookup = memoize(finish_key)

    def resolve(value):
        kind = type(value)
        if kind is int or kind is str:
            return lookup(value)
        if kind is bytes:
            # A separate key shape keeps byte strings apart from text.
            return lookup(bytes, value)
        return finish(value)

    if repeated:
        def both(item):
            return resolve(prepare(item))

        return _complete(tuple(map(memoize(both), items)), n)

    # Keep the iterator lazy. The first part of each window produces real
    # answers while checking for hits after preparation, even on unique keys.
    prepared = map(prepare, items)
    output = []
    for start in range(0, n, 512):
        stop = min(n, start + 512)
        split = min(stop, start + 32)
        hits = lookup.cache_info().hits
        output.extend(map(resolve, islice(prepared, split - start)))
        _complete(output, split)
        if split < stop:
            apply = resolve if lookup.cache_info().hits > hits else finish
            output.extend(map(apply, islice(prepared, stop - split)))
            _complete(output, stop)
    return tuple(output)
