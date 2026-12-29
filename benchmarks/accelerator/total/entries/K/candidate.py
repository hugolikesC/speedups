"""Cache recurring finish keys without wrapping short jobs."""


def _sample(values):
    # Disjoint even and odd positions. Within each parity the stride is
    # odd, so it traverses short power-of-two cycles.
    step = 4 * (int(len(values) ** 0.5) // 4) + 2
    return values[::step] + values[1::step + 4]


def _complete(finish, values):
    small = len(values) <= 64
    probe = values if small else _sample(values)
    known = dict.fromkeys(probe)
    if len(probe) - len(known) < (1 if small else 2):
        return map(finish, values)
    if not small and 2 * len(known) > len(probe):
        from functools import cache
        # Copy wrapper metadata from our adapter, never from the callback.
        return map(cache(lambda key: finish(key)), values)

    # A compact vocabulary may already be fully covered by the sample.
    known.update(zip(known, map(finish, known)))
    if not small:
        try:
            return tuple(map(known.__getitem__, values))
        except KeyError:
            missing = dict.fromkeys(values)
            for key in known:
                del missing[key]
            known.update(zip(missing, map(finish, missing)))
    return map(known.__getitem__, values)


def run(prepare, finish, items):
    n = len(items)
    if n < 2:
        return (finish(prepare(items[0])),) if n else ()
    if n == 2:
        a, b = items
        x = prepare(a)
        y = x if a == b else prepare(b)
        return (finish(x),) * 2 if x == y else (finish(x), finish(y))

    first = items[0]
    if n <= 64:
        copies = items.count(first)
        if copies == n:
            return (finish(prepare(first)),) * n
        merge = copies > 1
    else:
        if first == items[-1] and items.count(first) == n:
            return (finish(prepare(first)),) * n
        probe = _sample(items)
        merge = len(probe) - len(set(probe)) >= 2

    raw = dict.fromkeys(items) if merge else None
    values = tuple(map(prepare, raw if merge else items))
    m = len(values)
    if values[0] == values[-1] and values.count(values[0]) == m:
        return (finish(values[0]),) * n

    completed = _complete(finish, values) if m > 2 else map(finish, values)
    if raw is None:
        return tuple(completed)
    raw.update(zip(raw, completed))
    return tuple(map(raw.__getitem__, items))
