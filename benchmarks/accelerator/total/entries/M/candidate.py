"""Use verified cycles and selective memoization within one total map."""


def _tile(block, size):
    copies, rest = divmod(size, len(block))
    return block * copies + block[:rest]


def _plan(keys):
    # Positive is a verified period, zero is direct, negative means memoize.
    n = len(keys)
    if n < 16:
        return 0
    step = 1 << (n.bit_length() // 2)
    sample = keys[:step] + keys[step:n - 1:step] + keys[-1:]
    count = len(set(sample))
    if count == len(sample):
        return 0
    if count == 1:
        return 1 if keys.count(keys[0]) == n else -1

    if keys[0] != keys[1]:
        try:
            period = keys.index(keys[0], 1, n // 2 + 1)
        except ValueError:
            pass
        else:
            if keys[:step] == keys[period:period + step]:
                if _tile(keys[:period], n) == keys:
                    return period
    return -1 if len(sample) - count >= 2 else 0


def _evaluate(prepare, finish, rows):
    keys = tuple(map(prepare, rows))
    period = _plan(keys)
    if period > 0:
        return _tile(tuple(map(finish, keys[:period])), len(keys))
    if period < 0:
        from functools import cache
        # Wrap our function so cache never reads metadata from the callback.
        memo = cache(lambda key: finish(key))
        return tuple(map(memo, keys))
    return tuple(map(finish, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return tuple(map(finish, map(prepare, items)))
    period = _plan(items)
    if period == 1:
        return (finish(prepare(items[0])),) * n
    if period > 0:
        return _tile(_evaluate(prepare, finish, items[:period]), n)
    if period < 0:
        distinct = dict.fromkeys(items)
        answers = _evaluate(prepare, finish, distinct)
        # Replacing existing values preserves the key order used above.
        distinct.update(zip(distinct, answers))
        return tuple(map(distinct.__getitem__, items))
    return _evaluate(prepare, finish, items)
