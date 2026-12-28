"""Use local repetition evidence to share only selected parts of a batch."""


def _mapped(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _shared(cached, block, sample):
    # A repeated leading key suggests a period. Verify every shifted pair.
    if sample.count(sample[0]) > 1:
        step = block.index(block[0], 1)
        if 2 * step <= len(block) and block[:4] == block[step:step + 4]:
            if block[step:] == block[:-step]:
                part = _mapped(cached, block[:step])
                copies, tail = divmod(len(block), step)
                return part * copies + part[:tail]
    return _mapped(cached, block)


def run(function, items):
    n = len(items)
    if n < 96:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _mapped(function, items)
    for item in items:
        if type(item) is not kind:
            return _mapped(function, items)

    out = []
    previous = ()
    cached = None
    for start in range(0, n, 512):
        block = items[start:start + 512]
        if block == previous:
            out.extend(out[-len(block):])
            continue
        previous = block
        if len(block) > 64:
            mid = len(block) // 2
            sample = block[:16] + block[mid - 16:mid + 16] + block[-16:]
        else:
            sample = block

        if len(set(sample)) * 8 > len(sample) * 7:
            out.extend(map(function, block))
            if len(out) != start + len(block):
                raise RuntimeError("callback raised StopIteration")
        else:
            if cached is None:
                from functools import lru_cache
                cached = lru_cache(3072)(lambda key: function(key))
            out.extend(_shared(cached, block, sample))

    return tuple(out)
