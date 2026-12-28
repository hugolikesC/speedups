"""One-shot map with bounded, local detection of repeated values."""


def _repeats(items, start, end):
    # Spread adjacent pairs across this block to catch runs and cycles.
    step = max(2, (end - start) // 32)
    sample = items[start:end:step] + items[start + 1:end:step]
    return len(set(sample)) + 2 < len(sample)


def _adaptive(function, items, n):
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (function(items[0]),) * n

    output = None
    lookup = {}
    for start in range(0, n, 1024):
        end = min(start + 1024, n)
        if lookup and items[start] in lookup:
            try:
                output.extend(map(lookup.__getitem__, items[start:end]))
                continue
            except KeyError:
                del output[start:]
        if len(lookup) > 3072:
            lookup.clear()
        if not _repeats(items, start, end):
            if output is None:
                continue
            output.extend(map(function, items[start:end]))
            if len(output) != end:
                raise RuntimeError("callback raised StopIteration")
            continue

        if output is None:
            # Delay the direct prefix so a wholly fresh job needs no accumulator.
            output = []
            if start:
                from itertools import islice
                output.extend(map(function, islice(items, start)))
                if len(output) != start:
                    raise RuntimeError("callback raised StopIteration")

        block = items[start:end]
        if not lookup:
            lookup = dict.fromkeys(block)
            for key in lookup:
                lookup[key] = function(key)
        else:
            for key in dict.fromkeys(block):
                if key not in lookup:
                    lookup[key] = function(key)
        results = map(lookup.__getitem__, block)
        if end == n and not start:
            return tuple(results)
        output.extend(results)
    return None if output is None else tuple(output)


def run(function, items):
    n = len(items)
    if n >= 64:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            for item in items:
                if type(item) is not kind:
                    break
            else:
                try:
                    answer = _adaptive(function, items, n)
                except StopIteration as error:
                    raise RuntimeError("callback raised StopIteration") from error
                if answer is not None:
                    return answer

    answer = tuple(map(function, items))
    if len(answer) != n:
        raise RuntimeError("callback raised StopIteration")
    return answer
