"""Batch mapping with a bounded index for locally recurring inputs."""


def _apply(function, source):
    values = tuple(map(function, source))
    if len(values) != len(source):
        raise RuntimeError("callback raised StopIteration")
    return values


def _build(function, block, prior):
    n = len(block)
    if block[0] == block[-1] and block.count(block[0]) == n:
        keys = {block[0]: None}
    else:
        if n >= 256:
            mid = n // 2
            probe = block[:mid:11] + block[mid:-24:13] + block[-24:]
            seen = set(probe)
            if len(seen) == len(probe) and (not prior or seen.isdisjoint(prior)):
                return None
        keys = dict.fromkeys(block)
        if len(keys) == n and not prior:
            return None

    if prior:
        missing = []
        for key in keys:
            if key in prior:
                keys[key] = prior[key]
            else:
                missing.append(key)
    else:
        missing = keys
    keys.update(zip(missing, _apply(function, missing)))
    return keys


def run(function, items):
    n = len(items)
    if n < 16:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    for item in items:
        if type(item) is not kind:
            return _apply(function, items)

    from operator import itemgetter

    prior = None
    output = []
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if prior:
            try:
                hits = itemgetter(*block)(prior)
            except KeyError:
                pass
            else:
                if len(block) == 1:
                    output.append(hits)
                else:
                    output.extend(hits)
                continue
        prior = _build(function, block, prior)
        if prior is None:
            values = _apply(function, block)
        elif len(prior) == 1:
            values = (prior[block[0]],) * len(block)
        else:
            values = itemgetter(*block)(prior)
        if n <= 2048:
            return values
        output.extend(values)
    return tuple(output)
