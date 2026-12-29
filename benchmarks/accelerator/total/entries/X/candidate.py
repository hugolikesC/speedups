"""Use paired samples to separate changing and repetitive regions at either stage."""


def _stage(keys, evaluate):
    n = len(keys)
    if n < 48:
        return evaluate(keys)

    half = n // 2
    step = int(n ** 0.5) | 1
    left = keys[:half:step] + keys[1:half:step]
    right = keys[half::step] + keys[half + 1::step]
    size = len(left) + len(right)
    sample = dict.fromkeys(left + right)
    distinct = len(sample)
    if size - distinct < 3:
        return evaluate(keys)

    # Split only when one side shows internal repeats. Recurse on that side.
    if n >= 96 and distinct >= min(len(left), len(right)):
        early = len(set(left)) < len(left)
        late = len(set(right)) < len(right)
        if early and not late:
            return _stage(keys[:half], evaluate) + evaluate(keys[half:])
        if late and not early:
            return evaluate(keys[:half]) + _stage(keys[half:], evaluate)

    if distinct == 1 and keys.count(keys[0]) == n:
        return evaluate(keys[:1]) * n

    dense = 1 < distinct <= size // 4
    if dense:
        # A second, coprime stride checks for alignment with regular rows.
        extra = keys[step // 2::step + 2]
        sample.update(dict.fromkeys(extra))
        dense = 4 * len(sample) <= size + len(extra)
    if dense:
        # A small vocabulary may already be complete. Keep every computed
        # answer if the gather finds a key outside the sample.
        table = dict(zip(sample, evaluate(sample)))
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            missing = dict.fromkeys(keys)
            for key in sample:
                del missing[key]
            table.update(zip(missing, evaluate(missing)))
    else:
        domain = dict.fromkeys(keys)
        if 4 * len(domain) > 3 * n:
            return evaluate(keys)
        table = dict(zip(domain, evaluate(domain)))
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    if len(items) < 48:
        return tuple(map(finish, map(prepare, items)))

    def finish_all(values):
        return tuple(map(finish, values))

    def both(raw):
        if len(raw) < 48:
            return tuple(map(finish, map(prepare, raw)))
        return _stage(tuple(map(prepare, raw)), finish_all)

    return _stage(items, both)
