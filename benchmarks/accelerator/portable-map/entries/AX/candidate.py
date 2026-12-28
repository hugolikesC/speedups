"""A first-batch map with local repetition detection."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map interprets a callback's StopIteration as the end of its input.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _sample(items, start, stop):
    # A stride and a final contiguous strip cover every possible pair distance.
    edge = max(start, stop - 16)
    return items[start:edge:16] + items[edge:stop]


def run(function, items):
    n = len(items)
    if n < 96:
        return _direct(function, items)

    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    answers = []
    saved = {}
    for start in range(0, n, 1024):
        stop = min(start + 1024, n)
        middle = (start + stop) // 2
        probe = _sample(items, start, middle) + _sample(items, middle, stop)
        distinct = len(set(probe))
        block = items[start:stop]
        if distinct == len(probe):
            values = _direct(function, block)
        else:
            if len(saved) + len(block) > 4096:
                saved.clear()
            uniform = distinct == 1 and block.count(block[0]) == len(block)
            keys = dict.fromkeys(block[:1] if uniform else block)
            try:
                if not saved:
                    saved = keys
                    for key in saved:
                        saved[key] = function(key)
                else:
                    for key in keys:
                        if key not in saved:
                            saved[key] = function(key)
            except StopIteration as exc:
                raise RuntimeError("callback raised StopIteration") from exc
            if uniform:
                values = (saved[block[0]],) * len(block)
            else:
                values = tuple(map(saved.__getitem__, block))
        if stop == n and not start:
            return values
        answers.extend(values)
    return tuple(answers)
