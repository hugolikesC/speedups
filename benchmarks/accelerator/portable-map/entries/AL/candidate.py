"""Map one batch with optional bounded reuse in repetitive regions."""


def run(function, items):
    n = len(items)
    if not n:
        return ()
    if n == 1:
        try:
            return (function(items[0]),)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error

    if n >= 64:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            # Identity also bypasses equality defined on a custom metaclass.
            for item in items:
                if type(item) is not kind:
                    break
            else:
                return _homogeneous(function, items)

    result = tuple(map(function, items))
    # map treats a callback's StopIteration as exhaustion.
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result


def _homogeneous(function, items):
    n = len(items)
    first = items[0]
    if first == items[1] == items[-1] and items.count(first) == n:
        try:
            return (function(first),) * n
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error

    memo = None
    result = []
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        size = len(block)
        apply = function
        if size >= 64:
            # Cover short runs and a spread of positions within this block.
            sample = block[:32] + block[32::max(1, size // 64)]
            if 8 * len(set(sample)) <= 7 * len(sample):
                if memo is None:
                    from functools import cache
                    memo = cache(lambda key: function(key))
                elif memo.cache_info().currsize + size > 4096:
                    memo.cache_clear()
                apply = memo

        if size == n:
            result = tuple(map(apply, block))
        else:
            result.extend(map(apply, block))
        if len(result) != start + size:
            raise RuntimeError("callback raised StopIteration")
    return tuple(result)
