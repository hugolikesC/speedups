"""Sample actual results on cold blocks, then group or replay repeated work."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map also ends when the callback itself raises StopIteration.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _blocks(function, items):
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (function(items[0]),) * len(items)

    memo = {}
    out = []
    warm = False
    for start in range(0, len(items), 512):
        block = items[start:start + 512]
        prior = start - 512
        if start and block[0] == items[prior]:
            end = prior + len(block)
            if block == items[prior:end]:
                out.extend(out[prior:end])
                continue

        if warm:
            try:
                out.extend(map(memo.__getitem__, block))
                continue
            except KeyError:
                # Only lookups run inside the try. Keep the completed prefix.
                block = block[len(out) - start:]

        if len(memo) + len(block) > 4096:
            # Retain hits in the whole block, including the completed prefix.
            memo = {x: memo[x] for x in items[start:start + 512] if x in memo}

        if not warm or len(block) >= 64:
            # Adjacent pairs catch short runs. An odd stride varies alignment.
            stride = 2 * max(1, len(block) // 32) + 1
            sample = block[::stride] + block[1::stride]
            if len(set(sample)) == len(sample) and memo.keys().isdisjoint(sample):
                values = _direct(function, block)
                if len(block) == len(items):
                    return values
                out.extend(values)
                memo.update(zip(sample, values[::stride] + values[1::stride]))
                warm = False
                continue

        # Insertion order is first occurrence order, including on collisions.
        for x in dict.fromkeys(block):
            if x not in memo:
                memo[x] = function(x)
        out.extend(map(memo.__getitem__, block))
        warm = True
    return tuple(out)


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)
    try:
        return _blocks(function, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
