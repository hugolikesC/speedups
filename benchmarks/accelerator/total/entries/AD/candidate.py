"""Share repeated inputs and collapse adjacent runs of prepared keys."""


def _shared(finish, keys):
    answers = dict.fromkeys(keys)
    if len(answers) == len(keys):
        return tuple(map(finish, keys))
    for key in answers:
        answers[key] = finish(key)
    return tuple(map(answers.__getitem__, keys))


def _prepared(prepare, finish, source, width):
    stream = map(prepare, source)
    if len(source) <= width:
        return _shared(finish, tuple(stream))

    from itertools import chain, groupby, islice, repeat

    head = tuple(islice(stream, width))
    distinct = len(set(head))
    keys = chain(head, stream)
    if width - distinct < 2:
        return tuple(map(finish, keys))

    # For long runs, fuse preparation with adjacent equality checks. Only
    # changes of key need to consult the dictionary of earlier runs.
    if distinct * 8 <= width:
        runs = sum(1 for _ in groupby(head))
        if runs * 8 <= width:
            answers = {}
            result = []
            for key, group in groupby(keys):
                length = len(list(group))
                if length == len(source):
                    return (finish(key),) * length
                if key not in answers:
                    answers[key] = finish(key)
                result.extend(repeat(answers[key], length))
            return tuple(result)

    # Project dispersed repeats in one ordered lookup pass.
    return _shared(finish, tuple(keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 2:
        return (finish(prepare(items[0])),) if n else ()
    if n < 32:
        return tuple(map(finish, map(prepare, items)))

    # Sample both ends. A square-root sample grows slower than the batch.
    half = max(8, int(n ** 0.5) // 2)
    sample = items[:half] + items[-half:]
    distinct = len(set(sample))
    if distinct == 1 and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if len(sample) - distinct < 2:
        return _prepared(prepare, finish, items, len(sample))

    by_input = dict.fromkeys(items)
    values = _prepared(prepare, finish, by_input, len(sample))
    by_input.update(zip(by_input, values))
    return tuple(map(by_input.__getitem__, items))
