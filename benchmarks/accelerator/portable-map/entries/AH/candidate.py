"""Map short jobs directly and adapt within longer homogeneous batches."""


def _evaluate(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if not n:
        return ()
    if n < 64:
        return _evaluate(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _evaluate(function, items)
    for item in items:
        if type(item) is not kind:
            return _evaluate(function, items)

    if items[0] == items[n // 2] == items[-1] and items.count(items[0]) == n:
        return _evaluate(function, items[:1]) * n

    output = []
    known = {}
    hot = False
    while len(output) < n:
        start = len(output)
        end = min(n, start + (1024 if hot else 512))
        block = items[start:end]
        if hot:
            try:
                output.extend(map(known.__getitem__, block))
            except KeyError:
                # Only lookups ran here. Keep any prefix already appended.
                block = items[len(output):end]
            else:
                continue

        if len(known) + len(block) > 4096:
            known.clear()
        if not hot:
            # Vary the stride to reduce blind spots in periodic input.
            stride = (len(block) + 63) // 64 + (start // 512) % 2
            sample = block[::stride]
            if len(set(sample)) == len(sample) and (not known or known.keys().isdisjoint(sample)):
                values = _evaluate(function, block)
                if end == n and not start:
                    return values
                if end < n:
                    known.update(zip(sample, values[::stride]))
                output.extend(values)
                continue

        # Distinct missing keys keep first-occurrence order.
        if known:
            missing = [x for x in dict.fromkeys(block) if x not in known]
        else:
            missing = dict.fromkeys(block)
        values = _evaluate(function, missing)
        known.update(zip(missing, values))
        hot = 4 * len(missing) <= 3 * (end - start)
        if len(missing) == len(block):
            output.extend(values)
        else:
            output.extend(map(known.__getitem__, block))
    return tuple(output)
