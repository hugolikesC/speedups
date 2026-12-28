"""Bounded first-batch map with exact repetition checks."""


def _piece(function, block, previous):
    n = len(block)
    try:
        gap = block.index(block[0], 1)
    except ValueError:
        gap = n

    # The first recurrence suggests a period. Only full overlap proves it.
    if (2 * gap <= n and block[:8] == block[gap:gap + 8]
            and block[gap:] == block[:-gap]):
        block = block[:gap]
    elif gap * 2 > n and n >= 64:
        sample = block[:32] + block[-32:]
        if len(set(sample)) == 64 and block[0] not in previous:
            return [function(x) for x in block], {}

    if previous and block[0] in previous:
        try:
            return list(map(previous.__getitem__, block)), previous
        except KeyError:
            pass

    current = dict.fromkeys(block)
    for x in current:
        current[x] = previous[x] if x in previous else function(x)
    return list(map(current.__getitem__, block)), current


def run(function, items):
    try:
        if len(items) < 64:
            return tuple([function(x) for x in items])

        kind = type(items[0])
        if kind is not int and kind is not str and kind is not bytes:
            return tuple([function(x) for x in items])

        from itertools import repeat
        from operator import is_
        if not all(map(is_, map(type, items), repeat(kind))):
            return tuple([function(x) for x in items])

        if items[0] == items[-1] and items.count(items[0]) == len(items):
            return (function(items[0]),) * len(items)

        output = []
        last = ()
        lookup = {}
        for start in range(0, len(items), 2048):
            block = items[start:start + 2048]
            n = len(block)
            if last and block == last[:n]:
                begin = start - len(last)
                output.extend(output[begin:begin + n])
                continue
            last = block
            piece, lookup = _piece(function, block, lookup)
            copies, tail = divmod(n, len(piece))
            output.extend(piece if copies == 1 else piece * copies)
            if tail:
                output.extend(piece[:tail])
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("map callback raised StopIteration") from error
