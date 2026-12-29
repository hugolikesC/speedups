"""Select raw and intermediate reuse separately before emitting each block."""


def _missing(keys, saved):
    # Avoid indexing an entire block on weak evidence of repetition.
    n = len(keys)
    if n >= 64:
        span = min(32, n // 16)
        probe = keys[:span] + keys[span:-span:n // span] + keys[-span:]
        if len(set(probe)) > len(probe) - 2:
            if not saved or not any(map(saved.__contains__, probe)):
                return None

    distinct = dict.fromkeys(keys)
    fresh = [x for x in distinct if x not in saved] if saved else distinct
    # A misleading sample costs a scan, never speculative callback work.
    return fresh if 4 * len(fresh) <= 3 * n else None


def _answers(finish, values, saved):
    if len(values) > 1 and values[0] == values[-1]:
        first = values[0]
        if values.count(first) == len(values):
            from itertools import repeat
            if first not in saved:
                saved[first] = finish(first)
            return repeat(saved[first], len(values))

    fresh = _missing(values, saved)
    if fresh is None:
        return map(finish, values)
    if fresh:
        saved.update(zip(fresh, map(finish, fresh)))
    return map(saved.__getitem__, values)


def _block(prepare, finish, items, raw, saved):
    first = items[0]
    if first == items[-1] and items.count(first) == len(items):
        from itertools import repeat
        if first not in raw:
            value = prepare(first)
            if value not in saved:
                saved[value] = finish(value)
            raw[first] = saved[value]
        return repeat(raw[first], len(items))

    fresh = _missing(items, raw)
    if fresh is None:
        return _answers(finish, tuple(map(prepare, items)), saved)
    if fresh:
        values = tuple(map(prepare, fresh))
        raw.update(zip(fresh, _answers(finish, values, saved)))
    return map(raw.__getitem__, items)


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[n // 2] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    raw, saved = {}, {}
    width = 2048
    if n <= width:
        return tuple(_block(prepare, finish, items, raw, saved))
    from itertools import chain
    blocks = (_block(prepare, finish, items[i:i + width], raw, saved)
              for i in range(0, n, width))
    return tuple(chain.from_iterable(blocks))
