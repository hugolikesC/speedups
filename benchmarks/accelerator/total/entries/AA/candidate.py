"""Reduce each stage to a period or a set of distinct keys when useful."""


def _plan(keys):
    n = len(keys)
    first = keys[0]
    if first == keys[-1] and keys.count(first) == n:
        return keys[:1], False

    if n >= 64:
        # Sample both ends for local runs and the interior for distant copies.
        step = int(n ** 0.5)
        sample = keys[:step] + keys[step:-step:step] + keys[-step:]
        if len(set(sample)) == len(sample):
            return keys, False

        try:
            p = keys.index(first, 1, n // 2 + 1)
        except ValueError:
            p = 0
        if p > 1 and keys[1] == keys[p + 1] and keys[-1] == keys[(n - 1) % p]:
            if keys[p:] == keys[:-p]:
                return keys[:p], False

    index = dict.fromkeys(keys)
    if 4 * len(index) > 3 * n:
        return keys, False
    return index, True


def _expand(original, selected, indexed, answers):
    if indexed:
        # Assign values without changing the dictionary's key order.
        selected.update(zip(selected, answers))
        return map(selected.__getitem__, original)
    if len(original) == len(selected):
        return answers
    block = tuple(answers)
    copies, tail = divmod(len(original), len(block))
    return block * copies + block[:tail]


def run(prepare, finish, items):
    n = len(items)
    if n < 12:
        return tuple(map(finish, map(prepare, items)))

    raw, raw_index = _plan(items)
    if len(raw) == 1:
        return (finish(prepare(items[0])),) * n

    intermediate = tuple(map(prepare, raw))
    selected, indexed = _plan(intermediate)
    if len(selected) == n:
        return tuple(map(finish, intermediate))
    if len(selected) == 1:
        return (finish(intermediate[0]),) * n

    answers = _expand(intermediate, selected, indexed, map(finish, selected))
    return tuple(_expand(items, raw, raw_index, answers))
