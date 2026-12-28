"""Carry exact answers through hot stretches and restart blocks at misses."""


def _call(function, keys):
    answers = tuple(map(function, keys))
    if len(answers) != len(keys):
        raise RuntimeError("map callback raised StopIteration")
    return answers


def run(function, items):
    n = len(items)
    if n < 64:
        return _call(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _call(function, items)

    from itertools import filterfalse, repeat
    from operator import is_
    if not all(map(is_, map(type, items), repeat(kind))):
        return _call(function, items)
    if items[0] == items[n // 2] == items[-1] and items.count(items[0]) == n:
        return _call(function, items[:1]) * n

    out = []
    known = {}
    prior = None
    while len(out) < n:
        start = len(out)
        block = items[start:start + 512]
        if known:
            # Only dictionary reads here. Any prefix already appended is final.
            try:
                key = block[0]
                if key == block[-1] and block.count(key) == len(block):
                    out.extend(repeat(known[key], len(block)))
                else:
                    out.extend(map(known.__getitem__, block))
                continue
            except KeyError:
                start = len(out)
                block = items[start:start + 512]
        else:
            # A contiguous head plus spread samples can catch a late burst.
            sample = block[:16] + block[16::16]
            seen = set(sample)
            if prior and not prior.isdisjoint(seen):
                known.update(zip(items[prior_start:start], out[prior_start:start]))
            elif len(seen) == len(sample):
                if len(block) == n:
                    return _call(function, block)
                prior = seen
                prior_start = start
                out.extend(_call(function, block))
                continue
            prior = None
            del seen, sample

        keys = dict.fromkeys(block)
        fresh = tuple(filterfalse(known.__contains__, keys)) if known else keys
        known.update(zip(fresh, _call(function, fresh)))
        if len(block) == n:
            return tuple(map(known.__getitem__, block))
        if len(keys) == 1:
            out.extend(repeat(known[block[0]], len(block)))
        else:
            out.extend(map(known.__getitem__, block))

        if len(out) == n:
            break
        if 4 * len(fresh) > 3 * len(block):
            known.clear()
        elif len(known) > 3584:
            known = {key: known[key] for key in keys}
    return tuple(out)
