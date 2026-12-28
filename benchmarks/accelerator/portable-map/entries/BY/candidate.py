"""Bounded first-batch mapping for a mixture of runs and changing regions."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    if len(items) >= 64:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            from itertools import repeat
            from operator import is_

            if all(map(is_, map(type, items), repeat(kind))):
                try:
                    return _blocks(function, items)
                except StopIteration as error:
                    raise RuntimeError("callback raised StopIteration") from error
    return _direct(function, items)


def _blocks(function, items):
    from itertools import groupby, repeat

    n = len(items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (function(items[0]),) * n

    out = []
    previous = None
    memo = None
    for start in range(0, n, 1024):
        block = items[start:start + 1024]
        size = len(block)
        if block == previous:
            out.extend(out[-size:])
            continue
        previous = block

        # Paired samples spread across this block pick up both runs and cycles.
        stride = max(2, size // 32)
        sample = block[::stride] + block[1::stride]
        if len(set(sample)) + 1 < len(sample):
            if memo is None:
                from functools import lru_cache

                memo = lru_cache(3072)(lambda x: function(x))
            if size >= 32 and block[:12] == block[1:13] and block[-13:-1] == block[-12:]:
                for key, group in groupby(block):
                    out.extend(repeat(memo(key), len(tuple(group))))
                continue
            apply = memo
        else:
            apply = function

        if size == n:
            return _direct(apply, block)
        out.extend(map(apply, block))
        if len(out) != start + size:
            raise RuntimeError("callback raised StopIteration")
    return tuple(out)
