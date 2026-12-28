"""Adapt a single ordered map to changing stretches of repeated values."""


def _compute(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 64:
        return _compute(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _compute(function, items)
    for item in items:
        if type(item) is not kind:
            return _compute(function, items)

    answers = []
    saved = {}
    width = 128
    while len(answers) < n:
        start = len(answers)
        block = items[start:start + width]
        if saved:
            # extend keeps the successful prefix when a dictionary read fails.
            try:
                answers.extend(map(saved.__getitem__, block))
            except KeyError:
                start = len(answers)
                width = 128
                block = items[start:start + width]
            else:
                width = min(4096, 2 * width)
                continue

        keys = dict.fromkeys(block)
        # A long cycle can look unique inside every short block. Recover
        # recent pairs from the completed output only on evidence of reuse.
        if not saved and start >= 384 and len(keys) >= 256:
            lo = max(0, start - 4096)
            if len(keys.keys() & items[lo:start:128]) >= 3:
                saved = dict(zip(items[lo:start], answers[lo:]))
        missing = [x for x in keys if x not in saved] if saved else keys
        if 4 * len(missing) > 3 * len(block):
            saved.clear()
            answers.extend(_compute(function, block))
            width = min(512, 2 * width) if len(missing) == len(block) else 128
        else:
            if len(saved) + len(missing) > 4096:
                saved = {x: saved[x] for x in keys if x in saved}
            saved.update(zip(missing, _compute(function, missing)))
            answers.extend(map(saved.__getitem__, block))
            width = 2 * len(block)
    return tuple(answers)
