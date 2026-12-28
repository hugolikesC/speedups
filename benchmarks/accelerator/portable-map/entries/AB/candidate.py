"""Reconsider reuse in each window, with an exact shortcut for repeated runs."""


def _apply(function, items):
    values = tuple(map(function, items))
    # map can present a callback's StopIteration as the end of the input.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _period(block):
    try:
        step = block.index(block[0], 1, len(block) // 2 + 1)
    except ValueError:
        return 0
    if step == 1:
        return 1 if block.count(block[0]) == len(block) else 0
    return step if block[step:] == block[:-step] else 0


def run(function, items):
    n = len(items)
    if n < 64:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    for item in items:
        if type(item) is not kind:
            return _apply(function, items)

    previous = values = ()
    recent = set()
    memo = None
    output = []
    for start in range(0, n, 512):
        block = items[start:start + 512]
        size = len(block)
        if block == previous:
            output.extend(values)
            continue
        step = _period(block) if size >= 64 else 0
        if step:
            pattern = block[:step]
            if pattern == previous[-step:]:
                first = values[-step:]
            else:
                first = _apply(memo or function, pattern)
            cycles, tail = divmod(size, step)
            values = first * cycles + first[:tail]
            recent = set()
        elif size < 64:
            values = _apply(memo or function, block)
        else:
            # Different strides and adjacent samples limit alignment effects.
            mid = size // 2
            sample = (block[:8] + block[8:mid:13] + block[mid:mid + 8]
                      + block[mid + 8:-12:11] + block[-12:])
            distinct = set(sample)
            fresh = len(distinct - recent)
            recent = distinct
            if 12 * (len(sample) - fresh) >= len(sample):
                if memo is None:
                    from functools import lru_cache
                    # Wrapping a local function keeps the callback opaque.
                    def invoke(key):
                        return function(key)
                    memo = lru_cache(3072)(invoke)
                values = _apply(memo, block)
            else:
                values = _apply(function, block)
        if n <= 512:
            return values
        output.extend(values)
        previous = block
    return tuple(output)
