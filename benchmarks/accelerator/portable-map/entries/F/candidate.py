"""One-batch map with a direct path and a bounded rolling index."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _flush(function, items, output, stop):
    for start in range(len(output), stop, 1024):
        output.extend(_direct(function, items[start:min(start + 1024, stop)]))


def _likely(block, known):
    if known and (block[0] in known or block[-1] in known or block[len(block) // 2] in known):
        return True
    step = (len(block) + 47) // 48
    probe = block[:-16:step] + block[-16:]
    return len(set(probe)) + 1 < len(probe)


def _fill(function, block, known):
    keys = dict.fromkeys(block)
    missing = [x for x in keys if x not in known] if known else keys
    # Reserve space for the next 1024 input keys, retaining current hits.
    if len(known) + len(missing) > 3072:
        known = {x: known[x] for x in keys if x in known}
    known.update(zip(missing, _direct(function, missing)))
    return known


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    output = []
    known = {}
    for start in range(0, n, 1024):
        block = items[start:start + 1024]
        stop = start + len(block)
        prior = start - 1024
        copy = prior >= 0 and block[0] == items[prior] and block == items[prior:stop - 1024]
        if not copy and not _likely(block, known):
            continue
        # Leave unpromising spans pending until an actual shortcut appears.
        _flush(function, items, output, start)
        if copy:
            output.extend(output[prior:stop - 1024])
            continue
        if known and block[0] in known:
            try:
                output.extend(map(known.__getitem__, block))
                continue
            except KeyError:
                block = items[len(output):stop]
                if not _likely(block, known):
                    continue
        if block[0] == block[-1] and block.count(block[0]) == len(block):
            one = _direct(function, block[:1])
            if len(known) < 3072:
                known[block[0]] = one[0]
            output.extend(one * len(block))
            continue
        known = _fill(function, block, known)
        output.extend(map(known.__getitem__, block))

    if not output:
        return _direct(function, items)
    _flush(function, items, output, n)
    return tuple(output)
