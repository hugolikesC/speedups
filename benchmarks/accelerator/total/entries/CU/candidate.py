"""Reduce each stage by a verified period or by distinct keys."""


def _tile(block, size):
    copies, remainder = divmod(size, len(block))
    full = block * copies
    return full + block[:remainder] if remainder else full


def _plan(keys):
    n = len(keys)
    if n < 2:
        return keys, False
    if n < 16:
        return tuple(dict.fromkeys(keys)), False

    # The prefix and stride together witness every distance up to n // 2.
    width = int(n ** 0.5)
    sample = keys[:width] + keys[width::width]
    if len(set(sample)) == len(sample):
        return keys, False

    # Try just one candidate period. A wrong guess still permits grouping.
    seen = {}
    for i, key in enumerate(sample):
        pos = i if i < width else (i - width + 1) * width
        old = seen.setdefault(key, pos)
        if old != pos:
            period = pos - old
            break
    if period == 1:
        if keys[0] == keys[-1] and keys.count(keys[0]) == n:
            return keys[:1], True
    elif period <= n // 2 and keys[0] == keys[period] and keys[-1] == keys[-1 - period]:
        block = keys[:period]
        if _tile(block, n) == keys:
            return block, True
    return tuple(dict.fromkeys(keys)), False


def _expand(keys, reduced, answers, periodic):
    if len(keys) == len(reduced):
        return answers
    if periodic or len(reduced) == 1:
        return _tile(answers, len(keys))
    table = dict(zip(reduced, answers))
    if len(keys) < 256:
        return tuple(map(table.__getitem__, keys))
    from operator import itemgetter
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    raw, raw_period = _plan(items)
    prepared = tuple(map(prepare, raw))
    ready, ready_period = _plan(prepared)
    answers = tuple(map(finish, ready))
    rows = _expand(prepared, ready, answers, ready_period)
    return _expand(items, raw, rows, raw_period)
