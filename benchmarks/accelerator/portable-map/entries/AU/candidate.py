"""A bounded first-batch map with ordered, block-local result tables."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, part, previous, itemgetter):
    size = len(part)
    first = part[0]
    if first == part[-1] and part.count(first) == size:
        value = previous[first] if first in previous else function(first)
        return (value,) * size, {first: value}

    if previous:
        gather = itemgetter(*part)
        try:
            return gather(previous), previous
        except KeyError:
            pass

    # Sample keys only. A cold group does not disable reuse later.
    if size >= 256:
        step = size // 64
        sample = part[:16] + part[16::step]
        if len(set(sample)) == len(sample):
            if not previous or previous.keys().isdisjoint(sample):
                return _direct(function, part), {}

    table = dict.fromkeys(part)
    if not previous and len(table) * 4 >= size * 3:
        return _direct(function, part), {}

    # Replace only the values, keeping first-occurrence order.
    if previous:
        missing = object()
        for key in table:
            value = previous.get(key, missing)
            table[key] = function(key) if value is missing else value
    else:
        for key in table:
            table[key] = function(key)
        gather = itemgetter(*part)
    return gather(table), table


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if not (kind is str or kind is int or kind is bytes) or type(items[-1]) is not kind:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    try:
        if n <= 2048:
            return _block(function, items, {}, itemgetter)[0]
        result = []
        previous = {}
        last = ()
        for start in range(0, n, 2048):
            part = items[start:start + 2048]
            if part != last:
                row, previous = _block(function, part, previous, itemgetter)
                last = part
            result.extend(row)
        return tuple(result)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
