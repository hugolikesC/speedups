"""Route a total two-stage map by observed repetition in each key space."""


def _sample(values):
    # Adjacent pairs detect runs. An odd stride varies their alignment.
    step = int(len(values) ** 0.5) | 1
    pairs = values[::step] + values[1::step]
    keys = dict.fromkeys(pairs)
    return keys, len(pairs) - len(keys)


def _gather(values, keys, evaluate):
    # Try the observed vocabulary before building an index of the full batch.
    table = dict(zip(keys, evaluate(keys)))
    try:
        return tuple(map(table.__getitem__, values))
    except KeyError:
        pass
    # The gather touched no callbacks. Keep every completed answer.
    missing = dict.fromkeys(values)
    for key in keys:
        del missing[key]
    table.update(zip(missing, evaluate(missing)))
    return tuple(map(table.__getitem__, values))


def _stages(prepare, finish, inputs):
    values = tuple(map(prepare, inputs))
    if len(values) < 24:
        # A small pool of distinct raw keys can collapse again after prepare.
        keys = dict.fromkeys(values)
        if len(keys) == len(values):
            return tuple(map(finish, values))
        return _gather(values, keys, lambda pool: map(finish, pool))

    keys, repeats = _sample(values)
    if repeats < 2:
        return tuple(map(finish, values))
    if len(keys) == 1 and values.count(values[0]) == len(values):
        return (finish(values[0]),) * len(values)
    if repeats >= len(keys):
        return _gather(values, keys, lambda pool: map(finish, pool))

    # Bind the cache to a private adapter, leaving the supplied callable alone.
    from functools import cache
    shared = cache(lambda value: finish(value))
    return tuple(map(shared, values))


def run(prepare, finish, items):
    if not items:
        return ()
    if items[0] == items[-1] and items.count(items[0]) == len(items):
        return (finish(prepare(items[0])),) * len(items)
    if len(items) < 24:
        return tuple(map(finish, map(prepare, items)))

    keys, repeats = _sample(items)
    if repeats < 2:
        return _stages(prepare, finish, items)
    if repeats < len(keys):
        keys = dict.fromkeys(items)
    return _gather(items, keys, lambda pool: _stages(prepare, finish, pool))
