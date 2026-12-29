"""Use collisions in real prepared values to decide whether to index either stage."""


def _resolve(finish, values, seen, sample_size):
    if len(seen) == 1 and values.count(values[0]) == len(values):
        return (finish(values[0]),) * len(values)

    if 4 * len(seen) <= sample_size:
        # A small vocabulary might already be complete. Try one lookup pass.
        answers = dict(zip(seen, map(finish, seen)))
        try:
            return tuple(map(answers.__getitem__, values))
        except KeyError:
            # Only the lookup ran inside the try. Keep all completed answers.
            missing = dict.fromkeys(values)
            for key in seen:
                del missing[key]
            answers.update(zip(missing, map(finish, missing)))
    else:
        distinct = dict.fromkeys(values)
        if 8 * len(distinct) > 7 * len(values):
            return tuple(map(finish, values))
        distinct.update(zip(distinct, map(finish, distinct)))
        answers = distinct
    return tuple(map(answers.__getitem__, values))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[1] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    from itertools import chain, islice
    width = int((4 * n) ** 0.5)
    stream = map(prepare, items)
    head = tuple(islice(stream, width))
    seen = dict.fromkeys(head)
    # Equal inputs imply equal prepared values. Few collisions here also
    # rule out many raw repeats in this prefix without hashing the inputs.
    if width - len(seen) < 3:
        return tuple(map(finish, chain(head, stream)))

    first = dict(zip(items, head))
    if width - len(first) >= 3:
        raw = dict.fromkeys(items)
        if 8 * len(raw) > 7 * n:
            # A cluster at the front can overstate reuse for the full job.
            del raw
            if len(first) - len(seen) < 2:
                return tuple(map(finish, chain(head, stream)))
            return _resolve(finish, tuple(chain(head, stream)), seen, width)
        # The first distinct raw keys occur in the same order in both dicts.
        rest = islice(raw, len(first), None)
        reduced = chain(first.values(), map(prepare, rest))
        if len(first) - len(seen) < 2:
            rows = map(finish, reduced)
        else:
            rows = _resolve(finish, tuple(reduced), seen, len(first))
        # Only existing values change, so the iteration order stays fixed.
        raw.update(zip(raw, rows))
        return tuple(map(raw.__getitem__, items))

    return _resolve(finish, tuple(chain(head, stream)), seen, width)
