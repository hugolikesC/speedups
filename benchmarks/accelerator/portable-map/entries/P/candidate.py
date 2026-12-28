"""Exact type gate, short repeat detection and local lookup for one batch."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _lookup(function, block, table):
    if table:
        try:
            return tuple(map(table.__getitem__, block))
        except KeyError:
            pass  # No callback was made by the failed lookup.
    if len(table) + len(block) > 4096:
        table.clear()
    for key in dict.fromkeys(block):
        if key not in table:
            try:
                table[key] = function(key)
            except StopIteration as exc:
                raise RuntimeError("callback raised StopIteration") from exc
    return tuple(map(table.__getitem__, block))


def _block(function, block, kind, table):
    n = len(block)
    first = block[0]
    if first == block[-1] and block.count(first) == n:
        return _lookup(function, block[:1], table) * n
    if first in block[1:33]:
        step = block.index(first, 1)
        if 1 < step <= n // 2 and block[step:] == block[:-step]:
            motif = _lookup(function, block[:step], table)
            return motif * (n // step) + motif[:n % step]

    # Adjacent pairs reveal short runs that a single stride can miss.
    stride = max(2, n // 16)
    sample = block[::stride] + block[1::stride]
    if kind is int or max(map(len, sample)) <= 256:
        repeated = len(set(sample)) + 1 < len(sample)
    else:
        # Avoid hashing long fresh strings to decide whether to build a table.
        repeated = (sample.count(sample[0]) > 1 or sample.count(sample[-1]) > 1
                    or sample.count(sample[len(sample) // 2]) > 1)
    if repeated:
        return _lookup(function, block, table)
    return _direct(function, block)


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    if n <= 512:
        return _block(function, items, kind, {})
    result = []
    table = {}
    previous = reply = ()
    for start in range(0, n, 512):
        block = items[start:start + 512]
        if block == previous[:len(block)]:
            reply = reply[:len(block)]
        else:
            reply = _block(function, block, kind, table)
        result.extend(reply)
        previous = block
    return tuple(result)
