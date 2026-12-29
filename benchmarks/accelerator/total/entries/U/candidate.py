"""Two collision screens for a total two-stage map."""


def _width(n):
    # A power of two near sqrt(n), since a sample supplies many pairs.
    return 1 << (n.bit_length() // 2)


def _signal(sample):
    distinct = len(set(sample))
    return distinct if distinct + 2 <= len(sample) else 0


def _domain(keys, signal):
    if signal == 1 and keys.count(keys[0]) == len(keys):
        return keys[:1]
    distinct = dict.fromkeys(keys)
    # An unrepresentative sample need not force an extra scatter pass.
    return tuple(distinct) if 8 * len(distinct) <= 7 * len(keys) else keys


def _expand(keys, domain, answers):
    if len(domain) == len(keys):
        return answers
    if len(domain) == 1:
        return (next(iter(answers)),) * len(keys)
    lookup = dict(zip(domain, answers))
    return map(lookup.__getitem__, keys)


def _apply(prepare, finish, keys):
    prepared = map(prepare, keys)
    n = len(keys)
    if n < 32:
        return map(finish, prepared)

    from itertools import chain, islice
    prefix = tuple(islice(prepared, _width(n)))
    signal = _signal(prefix)
    stream = chain(prefix, prepared)
    if not signal:
        return map(finish, stream)
    values = tuple(stream)
    domain = _domain(values, signal)
    return _expand(values, domain, map(finish, domain))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    q = _width(n) // 4
    m = n // 2
    signal = _signal(items[:q] + items[m - q:m + q] + items[-q:])
    keys = _domain(items, signal) if signal else items
    answers = _apply(prepare, finish, keys)
    return tuple(_expand(items, keys, answers))
