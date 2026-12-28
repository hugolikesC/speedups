"""Carry exact results across neighboring blocks of a single batch."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _shared(function, block, memo):
    if memo:
        try:
            return tuple(map(memo.__getitem__, block))
        except KeyError:
            pass
    keys = dict.fromkeys(block)
    missing = [x for x in keys if x not in memo] if memo else keys
    if len(memo) + len(missing) > 4096:
        # Keep current hits even when the rest of the table must go.
        hits = {x: memo[x] for x in keys if x in memo}
        memo.clear()
        memo.update(hits)
    memo.update(zip(missing, _direct(function, missing)))
    return tuple(map(memo.__getitem__, block))


def _blocks(function, items):
    memo = {}
    previous = values = ()
    prior = set()
    for i in range(0, len(items), 512):
        block = items[i:i + 512]
        if block == previous:
            yield values
            continue

        mid = len(block) // 2
        sample = block if len(block) <= 48 else (
            block[:16] + block[mid - 8:mid + 8] + block[-16:]
        )
        keys = set(sample)
        shared = len(keys & prior)
        if (8 * len(keys) <= 7 * len(sample) or shared >= 2
                or (memo and 4 * len(memo.keys() & keys) >= len(keys))):
            if not memo and shared:
                # The previous block may have gone through plain map.
                memo.update(zip(previous, values))
            values = _shared(function, block, memo)
        else:
            memo.clear()
            values = _direct(function, block)
        previous, prior = block, keys
        yield values


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    first = items[0]
    if first == items[-1] == items[n // 2] and items.count(first) == n:
        return _direct(function, items[:1]) * n
    blocks = _blocks(function, items)
    if n <= 512:
        return next(blocks)
    from itertools import chain
    return tuple(chain.from_iterable(blocks))
