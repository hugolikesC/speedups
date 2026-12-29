"""Ordered mapping with exact expansion of blocks containing one or two runs."""


def _plan(keys):
    # Sample roughly the square root of the input in neighboring pairs.
    n = len(keys)
    step = int(n ** 0.5) | 1
    left, right = keys[::step], keys[1::step]
    sample = left + right
    distinct = len(set(sample))
    if distinct == len(sample):
        return 0
    if distinct == 1 and keys.count(keys[0]) == n:
        return 3
    if n >= 256:
        far = keys[16::step]
        aligned = sum(a == b == c for a, b, c in zip(left, right, far))
        if 4 * aligned >= 3 * len(far):
            return 2
    return 1


def _memo(function):
    from functools import cache

    def call(key):
        return function(key)

    return cache(call)


def _apply(function, keys, plan):
    if plan == 0:
        return tuple(map(function, keys))
    if plan == 3:
        return (function(keys[0]),) * len(keys)
    fetch = _memo(function)
    if plan == 1:
        return tuple(map(fetch, keys))

    out = []
    for i in range(0, len(keys), 64):
        block = keys[i:i + 64]
        last = block[-1]
        cut = block.index(last)
        tail = len(block) - cut
        # Only a complete suffix can account for every copy after cut.
        if block.count(last) == tail and (not cut or block.count(block[0]) == cut):
            if cut:
                out.extend((fetch(block[0]),) * cut)
            out.extend((fetch(last),) * tail)
        else:
            out.extend(map(fetch, block))
    return tuple(out)


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))
    plan = _plan(items)
    if not plan:
        prepared = tuple(map(prepare, items))
        return _apply(finish, prepared, _plan(prepared))

    post = finish if plan == 3 else _memo(finish)

    def both(key):
        return post(prepare(key))

    return _apply(both, items, plan)
