"""Fuse preparation with run detection when neighboring keys repeat."""


def _project(prepare, finish, rows):
    output, observed, answers = [], set(), {}
    for start in range(0, len(rows), 4096):
        end = min(start + 4096, len(rows))
        width = max(32, (end - start + 3) // 4)
        sample, pieces = [], []
        for at in range(start, end, width):
            head = tuple(map(prepare, rows[at:at + 32]))
            pieces.append((head, rows[at + 32:at + width]))
            sample.extend(head)

        # The sampled positions are consumed below without preparing them again.
        prior = len(observed)
        observed.update(sample)
        new = len(observed) - prior
        if len(sample) == end - start and new <= 1 and sample.count(sample[0]) == len(sample):
            key = sample[0]
            if key not in answers:
                answers[key] = finish(key)
            output.extend((answers[key],) * len(sample))
            continue
        if len(sample) - new < 4:
            for head, tail in pieces:
                output.extend(map(finish, head))
                output.extend(map(finish, map(prepare, tail)))
            continue

        if 8 * new <= len(sample):
            from itertools import chain, groupby, repeat
            if 8 * sum(1 for _ in groupby(sample)) <= len(sample):
                for head, tail in pieces:
                    for key, group in chain(groupby(head), groupby(tail, prepare)):
                        if key not in answers:
                            answers[key] = finish(key)
                        output.extend(repeat(answers[key], len(list(group))))
                continue

        # At least four sample positions reached this path, so the getter
        # always returns a tuple, including for tuple-valued answers.
        from operator import itemgetter
        keys = []
        for head, tail in pieces:
            keys.extend(head)
            keys.extend(map(prepare, tail))
        for key in dict.fromkeys(keys):
            if key not in answers:
                answers[key] = finish(key)
        output.extend(itemgetter(*keys)(answers))
    return output


def run(prepare, finish, items):
    n = len(items)
    if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 16:
        return tuple(map(finish, map(prepare, items)))

    # Check adjacent rows and a sparse sample across the rest of the input.
    stride = max(1, int(n ** 0.5) // 2)
    sample = items[:64] + items[64::stride]
    if len(sample) - len(set(sample)) >= max(4, len(sample) // 32):
        from operator import itemgetter
        table = dict.fromkeys(items)
        values = _project(prepare, finish, tuple(table))
        table.update(zip(table, values))
        return itemgetter(*items)(table)
    return tuple(_project(prepare, finish, items))
