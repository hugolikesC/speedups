"""One-shot map with a bounded dictionary and independent block decisions."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, items, known):
    if known:
        # Try a whole block of hits. No callback runs during this attempt.
        if items[0] in known:
            try:
                return tuple(map(known.__getitem__, items)), known
            except KeyError:
                pass
    elif len(items) >= 256:
        # Look across the block. Also catch cycles missed by the stride.
        sample = items[::16]
        if len(set(sample)) == len(sample) and items.count(items[0]) == 1:
            return _direct(function, items), known

    keys = dict.fromkeys(items)
    pending = [key for key in keys if key not in known] if known else keys
    if len(pending) * 4 > len(items) * 3:
        return _direct(function, items), {}

    if len(known) + len(pending) > 3072:
        known = {key: known[key] for key in keys if key in known}
    try:
        for key in pending:
            known[key] = function(key)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    if len(keys) == 1:
        return (known[items[0]],) * len(items), known
    return tuple(map(known.get, items)), known


def run(function, items):
    n = len(items)
    if n < 128:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for actual in map(type, items):
        if actual is not kind:
            return _direct(function, items)

    if n <= 1024:
        return _block(function, items, {})[0]

    out = []
    known = {}
    width = 1024
    start = 0
    while start < n:
        active = bool(known)
        values, known = _block(function, items[start:start + width], known)
        out.extend(values)
        start += width
        # Reconsider sooner after switching between direct and shared work.
        width = 1024 if active == bool(known) else 512
    return tuple(out)
