"""Map in order, indexing only repetitive blocks of plain immutable keys."""


def _eligible(items):
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return False
    from itertools import repeat
    from operator import is_
    return all(map(is_, map(type, items), repeat(kind)))


def _direct(function, items):
    result = tuple(map(function, items))
    # map treats a callback's StopIteration as exhaustion.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    if len(items) < 64 or not _eligible(items):
        return _direct(function, items)

    from itertools import repeat
    out = []
    cache = {}
    previous = ()
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        if block == previous:
            out.extend(out[-len(block):])
            continue
        previous = block
        first = block[0]
        if first == block[-1] and block.count(first) == len(block):
            keys = (first,)
        else:
            if cache:
                try:
                    out.extend(map(cache.__getitem__, block))
                    continue
                except KeyError:
                    # Only the already reconstructed prefix can have been added.
                    block = items[len(out):start + 1024]

            stride = (len(block) + 127) // 128
            sample = block[::stride]
            if 8 * len(set(sample)) > 7 * len(sample):
                out.extend(_direct(function, block))
                continue
            keys = dict.fromkeys(block)

        if len(cache) + len(keys) > 2048:
            cache.clear()
        try:
            for key in keys:
                if key not in cache:
                    cache[key] = function(key)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error

        if len(keys) == 1:
            out.extend(repeat(cache[block[0]], len(block)))
        else:
            out.extend(map(cache.__getitem__, block))
    return tuple(out)
