"""Per-job adaptive mapping with independent reuse before and after scoring."""

_LIMIT = 4096


class _Index(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, key):
        value = self[key] = self.fn(key)
        return value


def _indexed(fn, keys, index, values):
    # A block of indexed misses must earn its keep through actual hits.
    get = index.__getitem__
    start = len(values)
    initial = len(index)
    pos = start
    block = 32
    while pos < len(keys):
        values.extend(map(get, keys[pos:pos + block]))
        pos = len(values)
        if len(index) > _LIMIT or 2 * (len(index) - initial) > pos - start:
            values.extend(map(fn, keys[pos:]))
            return tuple(values), None
        block = 128
    if len(index) > 2 * len(keys):
        index = None
    return tuple(values), index


def _stage(fn, keys, old_keys, old_values, index):
    size = len(keys)
    if index is not None:
        return _indexed(fn, keys, index, [])

    # Delay indexing a previous frame until two real requests recur.
    if (old_values is not None and old_keys and
            len(old_keys) <= _LIMIT and len(old_keys) <= 2 * size and
            keys[0] in old_keys and keys[size // 2] in old_keys):
        index = _Index(fn)
        index.update(zip(old_keys, old_values))
        return _indexed(fn, keys, index, [])

    # Complete a real prefix. Its distinct evaluations also seed any index.
    head = keys[:32]
    unique = dict.fromkeys(head)
    computed = tuple(map(fn, unique))
    if len(unique) == 1 and keys.count(head[0]) == size:
        return computed * size, None
    promote = (len(unique) <= 24 or keys[32] in unique or
               keys[size // 2] in unique or keys[-1] in unique)
    if not promote and len(unique) == 32:
        return computed + tuple(map(fn, keys[32:])), None

    index = _Index(fn)
    index.update(zip(unique, computed))
    values = list(map(index.__getitem__, head))
    if not promote:
        values.extend(map(fn, keys[32:]))
        return tuple(values), None
    return _indexed(fn, keys, index, values)


def _answer(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        fields = dict(initial)

        def evaluate(item):
            return score(item, fields.__getitem__)
    else:
        evaluate = score

    answers = []
    old_items = old_raw = old_values = None
    sources = outputs = None
    for changes, items in frames:
        if changes:
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    old_items = sources = None
        if items == old_items:
            answers.append(answers[-1])
            continue

        if len(items) < 64:
            values = tuple(map(post, map(evaluate, items)))
            raw = sources = outputs = None
        else:
            raw, sources = _stage(evaluate, items, old_items, old_raw, sources)
            if raw == old_raw:
                values = old_values
            else:
                values, outputs = _stage(post, raw, old_raw, old_values, outputs)
        if k and values == old_values:
            answers.append(answers[-1])
        else:
            answers.append(_answer(values, k))
        old_items, old_raw, old_values = items, raw, values
    return tuple(answers)
