"""Map a batch with a type gate and a bounded window of reusable results."""


def _direct(function, items):
    result = tuple(map(function, items))
    # map treats a callback's StopIteration like exhaustion of its input.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, block, saved):
    if saved:
        try:
            return tuple(map(saved.__getitem__, block)), saved
        except KeyError:
            pass
    elif block[0] == block[-1] and block.count(block[0]) == len(block):
        # A constant run needs only one hash, even for long equal strings.
        one = _direct(function, block[:1])
        return one * len(block), {block[0]: one[0]}
    elif len(block) >= 512:
        # Look both near the start and throughout each new block.
        sample = block[:32] + block[32::32]
        if len(set(sample)) == len(sample):
            return _direct(function, block), None

    current = dict.fromkeys(block)
    if len(current) == len(block):
        return _direct(function, block), None
    if saved:
        absent = object()
        try:
            for key in current:
                value = saved.get(key, absent)
                current[key] = function(key) if value is absent else value
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc
    else:
        values = _direct(function, current)
        current.update(zip(current, values))
    if len(current) == 1:
        return (current[block[0]],) * len(block), current
    return tuple(map(current.__getitem__, block)), current


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    import itertools
    import operator
    if not all(map(operator.is_, map(type, items), itertools.repeat(kind))):
        return _direct(function, items)

    width = 2048
    if n <= width:
        return _block(function, items, None)[0]
    output = []
    previous = ()
    saved = None
    for start in range(0, n, width):
        block = items[start:start + width]
        if block != previous:
            reply, saved = _block(function, block, saved)
            previous = block
        output.extend(reply)
    return tuple(output)
