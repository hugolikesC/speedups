"""Reuse frequent keys and emit long runs from a single computed answer."""


def _plan(sample):
    # Choose direct mapping, key reuse, or run expansion.
    if 8 * len(set(sample)) > 7 * len(sample):
        return 0
    from itertools import groupby
    return 2 if 8 * sum(1 for _ in groupby(sample)) <= len(sample) else 1


def _runs(keys, lookup, prefix):
    from itertools import groupby, repeat
    if prefix is not None:
        yield prefix
    covered = recent = 0
    for index, (key, group) in enumerate(groupby(keys), 1):
        size = len(list(group))
        yield repeat(lookup(key), size)
        covered += size
        recent += size
        if index % 8 == 0:
            if recent < 64:
                # The source is already materialized. Resume at the first
                # unserved position regardless of groupby's lookahead.
                yield map(lookup, keys[covered:])
                return
            recent = 0


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))

    width = min(64, 8 + n // 32)
    start = (n - width) // 2
    plan = _plan(items[:width] + items[start:start + width] + items[-width:])
    if plan == 2 and items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    from itertools import chain, islice
    prefix = None
    if plan:
        from functools import cache
        keys = items
        post = cache(lambda value: finish(value))
        lookup = cache(lambda item: post(prepare(item)))
    else:
        prepared = map(prepare, items)
        head = tuple(islice(prepared, 3 * width))
        plan = _plan(head)
        keys = chain(head, prepared)
        if not plan:
            return tuple(map(finish, keys))
        from functools import cache, partial
        if plan == 2:
            from itertools import dropwhile, repeat
            from operator import eq
            # Dropping the first run retains its length by subtraction.
            # A uniform stream needs no full tuple of prepared values.
            keys = tuple(dropwhile(partial(eq, head[0]), keys))
            if not keys:
                return (finish(head[0]),) * n
        lookup = cache(lambda key: finish(key))
        if plan == 2:
            prefix = repeat(lookup(head[0]), n - len(keys))

    if plan == 1:
        return tuple(map(lookup, keys))
    return tuple(chain.from_iterable(_runs(keys, lookup, prefix)))
