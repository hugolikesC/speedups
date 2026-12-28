"""Map a batch with bounded reuse and periodic checks for changing traffic."""


def _direct(function, items):
    answer = tuple(map(function, items))
    # map treats a callback's StopIteration as the end of its input.
    if len(answer) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return answer


def _blocks(function, items):
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (function(items[0]),) * len(items)
    cache = {}
    output = []
    previous = ()
    bypass = 0
    for start in range(0, len(items), 512):
        block = items[start:start + 512]
        if block == previous:
            output.extend(output[-len(block):])
            continue
        previous = block

        if bypass:
            bypass -= 1
            sample = block[:4] + block[8:-4:16] + block[-4:]
            if len(set(sample)) == len(sample) and cache.keys().isdisjoint(sample):
                output.extend(_direct(function, block))
                continue

        keys = dict.fromkeys(block)
        if 4 * len(keys) >= 3 * len(block) and cache.keys().isdisjoint(keys):
            bypass = 3
            output.extend(_direct(function, block))
            continue

        bypass = 0
        if not cache or len(cache) + len(keys) > 2048:
            # Compact to the current working set, preserving hits across the cut.
            for x in keys:
                keys[x] = cache[x] if x in cache else function(x)
            cache = keys
        else:
            for x in keys:
                if x not in cache:
                    cache[x] = function(x)

        if len(keys) == 1:
            output.extend((cache[block[0]],) * len(block))
        else:
            output.extend(map(cache.get, block))
    return tuple(output)


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)
    try:
        return _blocks(function, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
