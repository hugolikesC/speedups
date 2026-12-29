"""Sample both key spaces, then expand only stages that show reuse."""


def _index(values):
    n = len(values)
    if n < 2:
        return None
    if n <= 32:
        index = dict.fromkeys(values)
        return None if len(index) == n else index
    width = int(n ** 0.5)
    # Separated pairs see local runs as well as distant matches. None of
    # their positions overlap each other or the two contiguous ends.
    stride = 2 * width
    probe = (values[:width] + values[-width:] +
             values[width:-width:stride] + values[width + 1:-width:stride])
    distinct = len(set(probe))
    if len(probe) - distinct < 2:
        return None
    if distinct == 1 and values.count(values[0]) == n:
        return {values[0]: None}
    return dict.fromkeys(values)


def _expand(values, index, answers):
    if len(index) == 1:
        return tuple(answers) * len(values)
    # Only replace values in the existing dictionary. Both iterators see
    # exactly the same insertion order, even when an answer is false.
    index.update(zip(index, answers))
    if len(values) <= 32:
        return tuple(map(index.get, values))
    from operator import itemgetter
    return itemgetter(*values)(index)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    raw = _index(items)
    prepared = tuple(map(prepare, raw or items))
    intermediate = _index(prepared)
    answers = map(finish, intermediate or prepared)
    if intermediate:
        answers = _expand(prepared, intermediate, answers)
    if raw:
        del prepared, intermediate
        answers = _expand(items, raw, answers)
    return tuple(answers)
