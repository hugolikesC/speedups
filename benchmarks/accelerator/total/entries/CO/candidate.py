"""Fold repeated halves, then gather answers by exact keys when useful."""


def _plan(values):
    n = len(values)
    if n < 2:
        return values, None, 1
    if values[0] == values[-1] == values[n // 2] and values.count(values[0]) == n:
        return values[:1], None, n

    copies = 1
    # The two cheap comparisons only rule out a fold. Verify the whole half.
    while n > 1 and n % 2 == 0:
        half = n // 2
        if values[0] != values[half] or values[half - 1] != values[-1]:
            break
        left = values[:half]
        if left != values[half:]:
            break
        copies *= 2
        values = left
        n = half

    if n >= 16:
        # About sqrt(n) adjacent pairs, with an odd step to vary alignment.
        step = (1 << ((n.bit_length() - 1) // 2)) + 1
        sample = values[::step] + values[1::step]
        if len(set(sample)) == len(sample):
            return values, None, copies

    distinct = dict.fromkeys(values)
    if 4 * len(distinct) <= 3 * n:
        return distinct, values, copies
    return values, None, copies


def _expand(plan, answers):
    keys, order, copies = plan
    if order is None:
        result = tuple(answers)
    else:
        from operator import itemgetter
        # Replace existing values only, preserving key order and dictionary size.
        keys.update(zip(keys, answers))
        result = itemgetter(*order)(keys)
    return result * copies


def run(prepare, finish, items):
    if len(items) < 32:
        return tuple(map(finish, map(prepare, items)))
    raw = _plan(items)
    middle = _plan(tuple(map(prepare, raw[0])))
    answers = _expand(middle, map(finish, middle[0]))
    return _expand(raw, answers)
