"""Find repeated sequences before indexing individual keys."""


def _sample_repeats(keys):
    n = len(keys)
    if n < 2:
        return False
    # The first step positions and gaps of at most step cover every distance.
    step = 1 << ((n.bit_length() - 1) // 2)
    sample = keys[:step] + keys[step:-step:step] + keys[-step:]
    return len(set(sample)) < len(sample)


def _plan(keys):
    n = len(keys)
    if n >= 2 and keys[0] == keys[1]:
        if keys[-1] == keys[0] and keys.count(keys[0]) == n:
            return keys[:1], None
        return keys, dict.fromkeys(keys)
    if not _sample_repeats(keys):
        return keys, None

    # Check just the opening key's first return. Cheap endpoint comparisons
    # reject most wrong periods before either large slice is allocated.
    try:
        p = keys.index(keys[0], 2, n - max(2, n // 16) + 1)
    except ValueError:
        p = 0
    if p and keys[p + 1] == keys[1] and keys[-p - 1] == keys[-1]:
        if keys[p:] == keys[:-p]:
            keys = keys[:p]
            if not _sample_repeats(keys):
                return keys, None

    return keys, dict.fromkeys(keys)


def _restore(n, keys, table, answers):
    if table is not None:
        from operator import itemgetter
        # Replace only existing values. Keys retain first-occurrence order.
        table.update(zip(table, answers))
        answers = itemgetter(*keys)(table)

    if len(answers) == n:
        return answers
    copies, remainder = divmod(n, len(answers))
    repeated = answers * copies
    return repeated + answers[:remainder] if remainder else repeated


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    raw, raw_table = _plan(items)
    middle = tuple(map(prepare, raw_table or raw))
    prepared, mid_table = _plan(middle)
    answers = tuple(map(finish, mid_table or prepared))
    expanded = _restore(len(middle), prepared, mid_table, answers)
    return _restore(len(items), raw, raw_table, expanded)
