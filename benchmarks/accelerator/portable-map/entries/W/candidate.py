"""Choose between streaming, exact repetition and cached lookups per block."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _gather(function, keys, saved):
    from operator import itemgetter
    take = itemgetter(*keys)
    if saved:
        try:
            return take(saved)
        except KeyError:
            pass
    distinct = dict.fromkeys(keys)
    missing = tuple(x for x in distinct if x not in saved) if saved else distinct
    if len(saved) + len(missing) > 2048:
        saved.clear()
        missing = distinct
    fresh = _direct(function, missing)
    saved.update(zip(missing, fresh))
    return fresh if len(fresh) == len(keys) else take(saved)


def _block(function, part, saved):
    n = len(part)
    if n < 16:
        return _direct(function, part)
    step = (n + 63) // 64
    sample = part if n <= 96 else part[:16] + part[16:-16:step] + part[-16:]
    seen = set(sample)
    hits = len(sample) - len(seen)
    if saved:
        hits += len(seen & saved.keys())
    if hits * 12 < len(sample):
        # A strided sample can miss repeated cycles of consecutive integers.
        if type(part[0]) is not int or max(seen) - min(seen) >= n // 2:
            return _direct(function, part)

    if len(seen) == 1 and part.count(part[0]) == n:
        return _direct(function, part[:1]) * n
    # The first recurrence suggests a period. Check every position.
    try:
        period = part.index(part[0], 1, n // 2 + 1)
    except ValueError:
        period = 0
    if period > 1 and part[1] == part[period + 1] and part[period:] == part[:-period]:
        cycle = _gather(function, part[:period], saved)
        turns, rest = divmod(n, period)
        return cycle * turns + cycle[:rest]
    return _gather(function, part, saved)


def run(function, items):
    if len(items) < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    from itertools import repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)
    saved = {}
    if len(items) <= 2048:
        return _block(function, items, saved)
    output = []
    previous = values = ()
    for start in range(0, len(items), 2048):
        part = items[start:start + 2048]
        if part != previous:
            previous = part
            values = _block(function, part, saved)
        output.extend(values)
    return tuple(output)
