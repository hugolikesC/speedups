"""Detect local repetition without building a job-wide key index."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _blocks(function, items):
    from operator import itemgetter

    known = {}
    previous = ()
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        # Adjacent pairs catch short runs. Include the entire trailing edge.
        edge = max(0, len(block) - 16)
        step = max(8, len(block) // 32)
        sample = block[:edge:step] + block[1:edge:step] + block[edge:]
        keys = set(sample)
        overlap = not keys.isdisjoint(previous)
        if not overlap and len(keys) == len(sample) and known.keys().isdisjoint(keys):
            values = _direct(function, block)
            previous, prior_items, prior_values = keys, block, values
            yield values
            continue

        # Recover recent results only when another block shows reuse.
        if overlap:
            known.clear()
            known.update(zip(prior_items, prior_values))
        elif len(known) > 1536:
            known.clear()
        previous = ()
        first = block[0]
        if len(keys) == 1 and block.count(first) == len(block):
            if first not in known:
                known[first] = function(first)
            yield (known[first],) * len(block)
            continue

        gather = itemgetter(*block)
        if first in known:
            try:
                ready = gather(known)
            except KeyError:
                pass
            else:
                yield ready
                continue

        for key in dict.fromkeys(block):
            if key not in known:
                known[key] = function(key)
        yield gather(known)


def run(function, items):
    if len(items) < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not bytes and kind is not str:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)
    if items[0] == items[-1] == items[len(items) // 2]:
        if items.count(items[0]) == len(items):
            return _direct(function, items[:1]) * len(items)

    # StopIteration escaping a direct callback in _blocks becomes RuntimeError
    # at the generator boundary. The map path checks for truncation separately.
    blocks = _blocks(function, items)
    if len(items) <= 1024:
        return next(blocks)
    from itertools import chain
    return tuple(chain.from_iterable(blocks))
