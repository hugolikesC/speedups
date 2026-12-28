"""A bounded first-batch map with a separate decision for each region."""


def _mapped(function, keys):
    values = tuple(map(function, keys))
    # With a fixed tuple or dictionary, only the callback can end the map early.
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    if len(items) < 48:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)

    import itertools
    import operator

    # Identity of types is safe even when equality on a metaclass is hostile.
    if not all(map(operator.is_, map(type, items), itertools.repeat(kind))):
        return _mapped(function, items)

    memo = {}
    parts = []
    previous = ()
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        if block == previous:
            parts.append(parts[-1])
            continue
        previous = block
        if len(memo) > 3072:
            memo.clear()  # Reserve a full block before either insertion path.

        first = block[0]
        if first == block[-1] and block.count(first) == len(block):
            if first not in memo:
                memo[first] = _mapped(function, block[:1])[0]
            parts.append((memo[first],) * len(block))
            continue

        if not memo and len(block) >= 128:
            sample = block[:8] + block[8:-8:32] + block[-8:]
            if len(set(sample)) == len(sample):
                parts.append(_mapped(function, block))
                continue

        keys = dict.fromkeys(block)
        missing = tuple(itertools.filterfalse(memo.__contains__, keys)) if memo else keys
        if 4 * len(missing) > 3 * len(block):
            memo.clear()
            parts.append(_mapped(function, block))
            continue
        if missing:
            memo.update(zip(missing, _mapped(function, missing)))
        parts.append(tuple(map(memo.__getitem__, block)))

    if len(parts) == 1:
        return parts[0]
    return tuple(itertools.chain.from_iterable(parts))
