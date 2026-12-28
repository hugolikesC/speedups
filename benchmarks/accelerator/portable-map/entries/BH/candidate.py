"""Bounded first-batch reuse for homogeneous exact integer and text keys."""


def _direct(function, items):
    answer = tuple(map(function, items))
    if len(answer) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return answer


def _eligible(items):
    kind = type(items[0])
    if kind is not bytes and kind is not str and kind is not int:
        return False
    if type(items[-1]) is not kind:
        return False
    from itertools import repeat
    from operator import is_
    return all(map(is_, map(type, items), repeat(kind)))


def _block(function, block, memo):
    n = len(block)
    if memo and block[0] in memo and block[-1] in memo:
        try:
            return tuple(map(memo.__getitem__, block))
        except KeyError:
            pass  # No callback ran, so a miss can safely restart the block.
    if n < 64:
        return _direct(function, block)
    if block[0] == block[-1] and block.count(block[0]) == n:
        return (function(block[0]),) * n

    mid = n // 2
    sample = block[:16] + block[mid:mid + 16] + block[-16:]
    if len(set(sample)) > 44:
        return _direct(function, block)
    keys = dict.fromkeys(block)
    if 4 * len(keys) > 3 * n:
        return _direct(function, block)
    if len(memo) + len(keys) > 2048:
        memo.clear()
    for key in keys:
        if key not in memo:
            memo[key] = function(key)
    return tuple(map(memo.__getitem__, block))


def _replies(function, items):
    memo = {}
    previous = ()
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        if block != previous:
            reply = _block(function, block, memo)
            previous = block
        yield reply


def run(function, items):
    n = len(items)
    if n < 64 or not _eligible(items):
        return _direct(function, items)
    try:
        if n <= 1024:
            return _block(function, items, {})
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (function(items[0]),) * n
        from itertools import chain
        return tuple(chain.from_iterable(_replies(function, items)))
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
