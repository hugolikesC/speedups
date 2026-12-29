"""Reduce the key sequence at each stage, then expand answers in reverse."""


def _basis(keys):
    n = len(keys)
    if n < 8:
        return keys

    # A match far from the anchor can reveal a long period. A miss can
    # still hide clusters at either end of the sequence.
    anchor = n // 4
    try:
        gap = keys.index(keys[anchor], anchor + 1) - anchor
    except ValueError:
        if keys[0] != keys[1] and keys[-1] not in keys[-17:-1]:
            return keys
    else:
        if keys[0] == keys[gap] and keys[-1] == keys[-1 - gap]:
            if gap == 1:
                if keys.count(keys[0]) == n:
                    return keys[:1]
            elif n % gap == 0:
                prefix = keys[:gap]
                if prefix * (n // gap) == keys:
                    return prefix
            elif keys[gap:] == keys[:-gap]:
                return keys[:gap]

    # A sample can overstate reuse. Avoid another pass through the table
    # when the full distinct count leaves little to save.
    distinct = dict.fromkeys(keys)
    return distinct if 8 * len(distinct) <= 7 * n else keys


def _restore(keys, basis, answers):
    if len(keys) == len(basis):
        return answers
    if type(basis) is tuple:
        copies, tail = divmod(len(keys), len(basis))
        return answers * copies + answers[:tail]

    from operator import itemgetter
    # Updating existing values preserves key order and dictionary size.
    basis.update(zip(basis, answers))
    return itemgetter(*keys)(basis)


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))
    raw = _basis(items)
    middle = tuple(map(prepare, raw))
    ready = _basis(middle)
    final = tuple(map(finish, ready))
    expanded = _restore(middle, ready, final)
    return _restore(items, raw, expanded)
