"""Resolve each block by direct mapping or an exact bulk dictionary lookup."""


def _resolve(keys, memo, compute, more):
    size = len(keys)
    first = keys[0]
    # This includes singletons, for which itemgetter would return a scalar.
    if first == keys[-1] and keys.count(first) == size:
        if first not in memo:
            memo[first] = compute(keys[:1])[0]
        return (memo[first],) * size

    returning = first in memo
    try_all = returning and keys[-1] in memo
    if not try_all:
        sample = keys if size < 64 else keys[:12] + keys[12:-12:size // 32] + keys[-12:]
        distinct = set(sample)
        if len(distinct) == len(sample) and memo.keys().isdisjoint(distinct):
            values = compute(keys)
            if more:
                memo.update(zip(keys[:4] + keys[-4:], values[:4] + values[-4:]))
            return values
        # Localize a transition between new and repetitive regions.
        if size >= 256:
            split = len(sample) // 2
            left = returning or len(set(sample[:split])) < split
            right = keys[-1] in memo or len(set(sample[split:])) < len(sample) - split
            if left != right:
                mid = size // 2
                return (_resolve(keys[:mid], memo, compute, more)
                        + _resolve(keys[mid:], memo, compute, more))

    from operator import itemgetter
    gather = itemgetter(*keys)
    if try_all:
        try:
            return gather(memo)
        except KeyError:
            pass

    from itertools import filterfalse
    unique = dict.fromkeys(keys)
    fresh = tuple(filterfalse(memo.__contains__, unique)) if memo else tuple(unique)
    if (size - len(fresh)) * (16 if more else 4) < size and not returning:
        return compute(keys)
    if fresh:
        memo.update(zip(fresh, compute(fresh)))
    return gather(memo)


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))

    source, middle = {}, {}

    def finish_all(keys):
        return tuple(map(finish, keys))

    def both(keys):
        return _resolve(tuple(map(prepare, keys)), middle, finish_all, more)

    out = []
    for start in range(0, n, 2048):
        more = start + 2048 < n
        part = _resolve(items[start:start + 2048], source, both, more)
        if len(part) == n:
            return part
        out.extend(part)
    return tuple(out)
