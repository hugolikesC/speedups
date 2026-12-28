"""First-call mapping with an exact type gate and bounded local reuse."""


def run(function, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (function(items[0]),)
        if n == 2:
            return function(items[0]), function(items[1])

        if n >= 6:
            kind = type(items[0])
            if kind is str or kind is int or kind is bytes:
                for x in items:
                    if type(x) is not kind:
                        break
                else:
                    if n <= 4096:
                        return _block(function, items)
                    first = items[0]
                    if first == items[1] == items[-1] and items.count(first) == n:
                        return (function(first),) * n
                    out = []
                    for i in range(0, n, 4096):
                        out.extend(_block(function, items[i:i + 4096]))
                    return tuple(out)

        # A list comprehension lets StopIteration escape the callback.
        return tuple([function(x) for x in items])
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error


def _block(function, items):
    n = len(items)
    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return (function(first),) * n

    # A short cycle can be replayed only after verifying the entire block.
    if n >= 16:
        try:
            p = items.index(first, 1, min(65, n // 2 + 1))
        except ValueError:
            pass
        else:
            if p > 1 and items[1] == items[p + 1] and items[p:] == items[:-p]:
                items = items[:p]

    values = dict.fromkeys(items)
    if len(values) == len(items):
        result = tuple([function(x) for x in items])
    else:
        for x in values:
            values[x] = function(x)
        result = tuple(map(values.get, items))

    if len(result) == n:
        return result
    copies, tail = divmod(n, len(result))
    return result * copies + result[:tail]
