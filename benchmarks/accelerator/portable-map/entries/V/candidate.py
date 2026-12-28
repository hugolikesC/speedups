"""Map in bounded blocks with sampled admission and exact ordered misses."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 32:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _apply(function, items)

    from itertools import filterfalse, repeat
    from operator import is_

    # Even comparing two types for equality can invoke a custom metaclass.
    if not all(map(is_, map(type, items), repeat(kind))):
        return _apply(function, items)

    memo = {}
    output = []
    for start in range(0, n, 1024):
        block = items[start:start + 1024]
        first = block[0]
        if first == block[-1] == block[len(block) // 2] and block.count(first) == len(block):
            if first not in memo:
                if len(memo) == 4096:
                    memo.popitem()
                memo[first] = _apply(function, (first,))[0]
            output.extend(repeat(memo[first], len(block)))
            continue

        # Copy a known prefix without running any callbacks inside this try.
        if memo and first in memo:
            try:
                output.extend(map(memo.__getitem__, block))
            except KeyError:
                block = block[len(output) - start:]
            else:
                continue

        # Sample fewer keys when a fresh text hash may read a lot of data.
        width = 16 if kind is not int and len(block[0]) >= 256 else 64
        stride = (len(block) + width - 1) // width
        sample = block[::stride]
        if len(set(sample)) == len(sample) and memo.keys().isdisjoint(sample):
            values = _apply(function, block)
            if len(block) == n:
                return values
            output.extend(values)
            if len(output) < n:
                if len(memo) + len(sample) > 4096:
                    memo.clear()
                memo.update(zip(sample, values[::stride]))
            continue

        ordered = dict.fromkeys(block)
        missing = tuple(filterfalse(memo.__contains__, ordered))
        if len(memo) + len(missing) > 4096:
            memo = {key: memo[key] for key in ordered if key in memo}
        memo.update(zip(missing, _apply(function, missing)))
        output.extend(map(memo.__getitem__, block))
    return tuple(output)
