"""Gather repeated results by value in bounded, ordered blocks."""


def _direct(function, items):
    answers = tuple(map(function, items))
    if len(answers) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return answers


def run(function, items):
    if len(items) < 24:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not int and kind is not str:
        return _direct(function, items)

    from itertools import chain, filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    cache = {}
    parts = []
    for start in range(0, len(items), 2048):
        block = items[start:start + 2048]
        if len(block) == 1:
            key = block[0]
            parts.append((cache[key],) if key in cache else _direct(function, block))
            break

        if not cache and len(block) >= 256:
            # Sample adjacent pairs throughout the block.
            sample = block[::8] + block[1::8]
            if len(set(sample)) == len(sample):
                parts.append(_direct(function, block))
                continue

        gather = itemgetter(*block)
        if cache:
            try:
                hit = gather(cache)
            except KeyError:
                pass
            else:
                parts.append(hit)
                continue

        keys = dict.fromkeys(block)
        missing = tuple(filterfalse(cache.__contains__, keys)) if cache else keys
        if len(missing) == len(block):
            cache.clear()
            parts.append(_direct(function, block))
            continue

        if len(cache) + len(missing) > 4096:
            # Retain hits needed now. The whole block fits in the new table.
            keep = tuple(filter(cache.__contains__, keys))
            cache = dict(zip(keep, map(cache.__getitem__, keep)))
        expected = len(cache) + len(missing)
        cache.update(zip(missing, map(function, missing)))
        if len(cache) != expected:
            raise RuntimeError("callback raised StopIteration")
        parts.append(gather(cache))

    return parts[0] if len(parts) == 1 else tuple(chain.from_iterable(parts))
