"""Gather shared results by key or by a dense first-occurrence number."""


def _gather(keys, sample, width, evaluate):
    compact = 3 * len(sample) <= width
    if compact:
        keys = tuple(keys)
        if len(sample) == 1 and keys.count(keys[0]) == len(keys):
            return evaluate(sample) * len(keys)

    from operator import itemgetter

    if compact:
        # Try the sampled keys first. No callback runs inside the lookup.
        select = itemgetter(*keys)
        sample.update(zip(sample, evaluate(sample)))
        try:
            return select(sample)
        except KeyError:
            more = dict.fromkeys(keys)
            for known in sample:
                del more[known]
            sample.update(zip(more, evaluate(more)))
            return select(sample)

    # len(slots) is read just before each setdefault. A new key gets the
    # next dense position. A repeat gets the position it already owns.
    from itertools import repeat

    slots = {}
    positions = tuple(map(slots.setdefault, keys, map(len, repeat(slots))))
    values = evaluate(slots)
    return itemgetter(*positions)(values)


def run(prepare, finish, items):
    if not items:
        return ()
    if len(items) < 8:
        if items.count(items[0]) == len(items):
            return (finish(prepare(items[0])),) * len(items)
        return tuple(map(finish, map(prepare, items)))

    from itertools import chain, islice

    def project(values):
        return tuple(map(finish, values))

    def resolve(records):
        stream = map(prepare, records)
        if len(records) < 8:
            return project(stream)
        width = 2 * int(len(records) ** 0.5)
        head = tuple(islice(stream, width))
        sample = dict.fromkeys(head)
        prepared = chain(head, stream)
        if width - len(sample) < 2:
            return project(prepared)
        return _gather(prepared, sample, width, project)

    side = int(len(items) ** 0.5)
    width = 2 * side
    sample = dict.fromkeys(items[:side] + items[-side:])
    if width - len(sample) < 2:
        return resolve(items)
    return _gather(items, sample, width, resolve)
