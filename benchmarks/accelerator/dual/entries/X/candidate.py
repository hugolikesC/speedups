"""Reuse final answers at the first output position for each intermediate."""


def _collect(keys, finish, count):
    answers = []
    positions = {}
    record = positions.setdefault
    kind = None
    groups = None
    # Pay for a prefix on the order of the square root of the job size.
    limit = min(4096, 2 << (count.bit_length() // 2))
    for key in keys:
        t = type(key)
        if t is not kind and (t is int or t is str or t is bytes):
            # Split only if another exact primitive type actually appears.
            if kind is not None:
                if groups is None:
                    groups = {kind: positions}
                if t not in groups:
                    groups[t] = {}
                positions = groups[t]
                record = positions.setdefault
            kind = t
        if t is kind:
            current = len(answers)
            first = record(key, current)
            if first != current:
                answers.append(answers[first])
                break
        answers.append(finish(key))
        if len(answers) == limit:
            answers.extend(map(finish, keys))
            return answers
    else:
        return answers

    # One type guard and one dictionary lookup on a hit. Only indices
    # come out of get, so even an opaque answer can be reused untouched.
    del groups
    lookup = positions.get
    for key in keys:
        if type(key) is kind:
            first = lookup(key)
            if first is not None:
                answers.append(answers[first])
                continue
            if len(positions) == 4096:
                positions.clear()
            positions[key] = len(answers)
        answers.append(finish(key))
    return answers


def run(prepare, finish, items):
    count = len(items)
    keys = map(prepare, items)
    try:
        if count < 16:
            answers = tuple(map(finish, keys))
        else:
            answers = _collect(keys, finish, count)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    # A callback inside map can also signal early exhaustion.
    if len(answers) != count:
        raise RuntimeError("callback raised StopIteration")
    return tuple(answers)
