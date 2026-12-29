"""Choose between streaming, cached lookup and expansion of equal runs."""


def _route(keys):
    # Spread adjacent pairs across the batch, at roughly square-root spacing.
    stride = (1 << (len(keys).bit_length() // 2)) + 1
    left = keys[::stride]
    right = keys[1::stride]
    sample = left + right
    distinct = len(set(sample))
    if len(sample) - distinct < 2:
        return "direct"
    if distinct == 1 and keys.count(keys[0]) == len(keys):
        return "constant"

    from operator import eq
    if 8 * sum(map(eq, left, right)) >= 7 * len(right):
        return "runs"
    return "cache"


def _expand(cached, keys, route):
    if route == "runs":
        from itertools import groupby
        result = []
        for key, group in groupby(keys):
            result.extend((cached(key),) * len(tuple(group)))
        return tuple(result)

    # A short cycle can avoid even the cache hits after its first copy.
    if keys[0] in keys[1:33]:
        p = keys.index(keys[0], 1)
        if (1 < p <= len(keys) // 2 and keys[-1] == keys[-1 - p]
                and keys[p:] == keys[:-p]):
            first = tuple(map(cached, keys[:p]))
            copies, rest = divmod(len(keys), p)
            return first * copies + first[:rest]
    return tuple(map(cached, keys))


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))
    source = _route(items)
    if source == "constant":
        return (finish(prepare(items[0])),) * len(items)
    if source == "direct":
        keys = tuple(map(prepare, items))
        route = _route(keys)
        if route == "direct":
            return tuple(map(finish, keys))
        if route == "constant":
            return (finish(keys[0]),) * len(keys)

    # Wrap local functions only. The callables themselves stay opaque.
    from functools import cache
    project = cache(lambda key: finish(key))
    if source == "direct":
        return _expand(project, keys, route)
    composed = cache(lambda item: project(prepare(item)))
    return _expand(composed, items, source)
