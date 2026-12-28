"""Carry a verified repeating block and a bounded dictionary within one map."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _cached(function, block, memo):
    if memo and block[0] in memo:
        try:
            return tuple(map(memo.__getitem__, block))
        except KeyError:
            pass
    fresh = dict.fromkeys(block)
    if len(memo) + len(fresh) > 3072:
        memo.clear()
    if memo:
        fresh = tuple(x for x in fresh if x not in memo)
    memo.update(zip(fresh, _direct(function, fresh)))
    return tuple(map(memo.__getitem__, block))


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    memo = {}
    output = []
    previous = answers = ()
    pos = 0
    while pos < n:
        block = items[pos:pos + (len(previous) or 512)]
        size = len(block)
        if block == previous[:size]:
            output.extend(answers[:size])
            pos += size
            continue
        if size < 512 and pos + size < n:
            block = items[pos:pos + 512]

        # Use the first return of the leading value as a candidate period.
        try:
            p = block.index(block[0], 1)
        except ValueError:
            p = 0
        if p and block[-1] == block[-1 - p] and block[p:] == block[:-p]:
            # End on a whole cycle to align the next comparison.
            copies = len(block) // p
            block = block[:copies * p]
            values = _cached(function, block[:p], memo) * copies
        else:
            if not memo and block[0] in previous:
                memo.update(zip(previous, answers))
            hit = memo and (block[0] in memo or block[-1] in memo
                            or block[len(block) // 2] in memo)
            if p or hit or block.count(block[-1]) > 1:
                values = _cached(function, block, memo)
            else:
                values = _direct(function, block)
        if len(block) == n:
            return values
        output.extend(values)
        previous, answers = block, values
        pos += len(block)
    return tuple(output)
