"""Bounded reuse for a single batch, with a direct path for distinct traffic."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    # Delay mapping the distinct-looking prefix. If it covers the whole
    # request, a single map builds the answer without slicing it into blocks.
    memo = None
    for start in range(0, n, 2048):
        end = min(n, start + 2048)
        if memo:
            block = items[start:end]
            if len(block) > 1:
                try:
                    row = itemgetter(*block)(memo)
                except KeyError:
                    pass
                else:
                    result.extend(row)
                    continue

        # A sparse grid plus one full stride catches long periodic runs.
        tail = max(start, end - 32)
        probe = items[start:tail:32] + items[tail:end]
        sample = set(probe)
        if len(sample) == len(probe) and (not memo or memo.keys().isdisjoint(sample)):
            if memo:
                result.extend(_direct(function, block))
            continue

        if not memo:
            from operator import itemgetter
            result = []
            memo = {}
            for offset in range(0, start, 2048):
                result.extend(_direct(function, items[offset:offset + 2048]))
            block = items[start:end]

        # At most two blocks of keys are live, including during a handover.
        fresh = dict.fromkeys(block)
        try:
            for key in fresh:
                fresh[key] = memo[key] if key in memo else function(key)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
        memo = fresh
        if len(memo) == 1:
            row = (memo[block[0]],) * len(block)
        else:
            row = itemgetter(*block)(memo)
        if n <= 2048:
            return row
        result.extend(row)

    return tuple(result) if memo else _direct(function, items)
