"""Fold a checked periodic suffix before grouping irregular repeats."""


def _stage(keys, evaluate, fold):
    n = len(keys)
    if n < 2:
        return evaluate(keys)
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        return evaluate(keys[:1]) * n
    if n < 16:
        return evaluate(keys)

    # End windows cover every offset of the sparse interior sample.
    step = 1 << (n.bit_length() // 2)
    sample = keys[:step] + keys[step:-step:step] + keys[-step:]
    if len(set(sample)) == len(sample):
        return evaluate(keys)

    if fold:
        anchor = keys[-1]
        first_end = keys.index(anchor) + 1
        if first_end < n:
            period = keys.index(anchor, first_end) + 1 - first_end
            if keys[-period - 8:-period] == keys[-8:]:
                # An incomplete first cycle can require one more full period.
                for keep in (max(period, first_end), first_end + period):
                    if keep + 8 <= n and keys[keep - period:-period] == keys[keep:]:
                        head = _stage(keys[:keep], evaluate, False)
                        block = head[-period:]
                        copies, tail = divmod(n - keep + period, period)
                        return head[:-period] + block * copies + block[:tail]

        # A late change in reuse can make a whole-batch dictionary wasteful.
        # Revisit only the repetitive half, so split sizes decrease geometrically.
        if n >= 256:
            h = len(sample) // 2
            early = len(set(sample[:h]))
            late = len(set(sample[-h:]))
            mid = n // 2
            if early == h and 4 * late <= 3 * h:
                return evaluate(keys[:mid]) + _stage(keys[mid:], evaluate, True)
            if late == h and 4 * early <= 3 * h:
                return _stage(keys[:mid], evaluate, True) + evaluate(keys[mid:])

    table = dict.fromkeys(keys)
    if 8 * len(table) > 7 * n:
        del table
        return evaluate(keys)

    from operator import itemgetter

    answers = evaluate(table)
    table.update(zip(table, answers))
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_batch(values):
        return tuple(map(finish, values))

    def prepare_batch(values):
        return _stage(tuple(map(prepare, values)), finish_batch, True)

    return _stage(items, prepare_batch, True)
