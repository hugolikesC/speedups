"""Map one batch with exact block replay and a bounded value index."""


def _direct(function, keys):
    result = tuple(map(function, keys))
    if len(result) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return result


def _lookup(function, keys, memo, size):
    if memo:
        try:
            return tuple(map(memo.__getitem__, keys))
        except KeyError:
            pass
    distinct = dict.fromkeys(keys)
    missing = distinct
    if memo:
        from itertools import filterfalse
        missing = tuple(filterfalse(memo.__contains__, distinct))
    if 4 * len(missing) > 3 * size:
        return _direct(function, keys)
    if len(memo) + len(missing) > 2048:
        memo.clear()
        missing = distinct
    memo.update(zip(missing, _direct(function, missing)))
    return tuple(map(memo.__getitem__, keys))


def _block(function, block, memo):
    n = len(block)
    pivot = block[n // 2]
    count = block.count(pivot)
    if count == 1 and (not memo or
            (pivot not in memo and block[0] not in memo and block[-1] not in memo)):
        return _direct(function, block)
    if count == n:
        return _lookup(function, block[:1], memo, n) * n
    if count > 1:
        first = block.index(pivot)
        step = block.index(pivot, first + 1) - first
        if (2 * step <= n and block[0] == block[step]
                and block[step:] == block[:-step]):
            base = _lookup(function, block[:step], memo, n)
            copies, tail = divmod(n, step)
            return base * copies + base[:tail]
    return _lookup(function, block, memo, n)


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not str and kind is not int:
        return _direct(function, items)
    from itertools import repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    if len(items) <= 512:
        return _block(function, items, {})
    memo = {}
    history = []
    output = []
    for start in range(0, len(items), 512):
        block = items[start:start + 512]
        for past, saved in history:
            if block == past[:len(block)]:
                output.extend(saved[:len(block)])
                break
        else:
            result = _block(function, block, memo)
            output.extend(result)
            history.append((block, result))
            if len(history) > 3:
                history.pop(0)
    return tuple(output)
