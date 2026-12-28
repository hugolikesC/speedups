"""First-batch map with a type gate and bounded, local duplicate detection."""


def _blocks(function, items):
    memo = {}
    for begin in range(0, len(items), 2048):
        block = items[begin:begin + 2048]
        n = len(block)
        first = block[0]
        copies = block.count(first)
        if copies == n:
            if not memo or first not in memo:
                memo = {first: function(first)}
            yield (memo[first],) * n
            continue

        # Try the previous table without running a callback on a partial hit.
        if memo and first in memo:
            try:
                row = tuple(map(memo.__getitem__, block))
            except KeyError:
                pass
            else:
                yield row
                continue

        if copies > 1 or block.count(block[-1]) > 1:
            fresh = dict.fromkeys(block)
            if 4 * len(fresh) <= 3 * n:
                for key in fresh:
                    fresh[key] = memo[key] if key in memo else function(key)
                memo = fresh
                del fresh
                yield tuple(map(memo.__getitem__, block))
                continue
            del fresh

        row = tuple(map(function, block))
        if len(row) != n:
            raise RuntimeError("callback raised StopIteration")
        yield row


def run(function, items):
    n = len(items)
    if n <= 2:
        if not n:
            return ()
        try:
            if n == 1:
                return (function(items[0]),)
            return function(items[0]), function(items[1])
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
    if n >= 24:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            for actual in map(type, items):
                if actual is not kind:
                    break
            else:
                # A StopIteration escaping a scalar call in this generator
                # becomes RuntimeError. Maps need a separate length check.
                rows = _blocks(function, items)
                if n <= 2048:
                    return next(rows)
                from itertools import chain
                return tuple(chain.from_iterable(rows))

    values = tuple(map(function, items))
    if len(values) != n:
        raise RuntimeError("callback raised StopIteration")
    return values
