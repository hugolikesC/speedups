"""Fold repeated requests, then share finishes where actual calls show reuse."""


def _raw_repeats(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return 0
    sample = items[::(len(items) + 15) // 16]
    if not all(type(x) is kind for x in sample):
        return 0
    count = len(set(sample))
    if 4 * count > 3 * len(sample):
        return 0
    from itertools import repeat
    from operator import is_

    # Sampling can request the type check, never authorize a lookup.
    return count if all(map(is_, map(type, items), repeat(kind))) else 0


def _stages(prepare, finish, items):
    n = len(items)
    if n < 64:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != n:
            raise RuntimeError("callback raised StopIteration")
        return values

    integers, text, binary = {}, {}, {}
    used = start = 0
    active = table = None
    span = 128
    out = []
    append = out.append
    while start < n:
        stop = min(n, start + span)
        misses = 0
        for i in range(start, stop):
            value = prepare(items[i])
            kind = type(value)
            if kind is not active:
                active = kind
                if kind is int:
                    table = integers
                elif kind is str:
                    table = text
                elif kind is bytes:
                    table = binary
                else:
                    table = None
            if table is not None:
                index = table.get(value)
                if index is not None:
                    append(out[index])
                    continue
                if used == 4096:
                    integers.clear()
                    text.clear()
                    binary.clear()
                    used = 0
                table[value] = i
                used += 1
            append(finish(value))
            misses += 1
            if misses == 16 and i < start + 20:
                # Keep the sampled entries while mapping the cold suffix.
                out.extend(map(finish, map(prepare, items[i + 1:stop])))
                if len(out) != stop:
                    raise RuntimeError("callback raised StopIteration")
                span = min(1024, span * 2)
                break
        start = stop
    return tuple(out)


def _group(prepare, finish, block):
    keys = tuple(dict.fromkeys(block))
    answers = _stages(prepare, finish, keys)
    if len(keys) == len(block):
        return answers
    if len(keys) == 1:
        return answers * len(block)
    from operator import itemgetter
    return itemgetter(*block)(dict(zip(keys, answers)))


def run(prepare, finish, items):
    try:
        hint = _raw_repeats(items) if len(items) >= 64 else 0
        if not hint:
            return _stages(prepare, finish, items)
        if hint == 1 and items.count(items[0]) == len(items):
            return (finish(prepare(items[0])),) * len(items)
        if len(items) <= 4096:
            return _group(prepare, finish, items)
        out = []
        for start in range(0, len(items), 4096):
            out.extend(_group(prepare, finish, items[start:start + 4096]))
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
