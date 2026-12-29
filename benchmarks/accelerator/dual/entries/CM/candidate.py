"""Order-preserving two-stage map with independent reuse decisions."""


def _raw_keys(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    sample = items[:2 * int(len(items) ** 0.5)]
    for item in sample:
        if type(item) is not kind:
            return None
    if len(set(sample)) == len(sample):
        return None
    for item in items:
        if type(item) is not kind:
            return None
    return dict.fromkeys(items)


def _pipeline(prepare, finish, source):
    size = len(source)
    values = map(prepare, source)
    if size < 16:
        answers = tuple(map(finish, values))
    else:
        # Each table maps an eligible value to a position in the output.
        tables = {int: {}, str: {}, bytes: {}}
        active = table = None
        answers = []
        append = answers.append
        span = int(size ** 0.5)
        stop = span
        for value in values:
            kind = type(value)
            if kind is not active:
                active = kind
                if kind is int or kind is str or kind is bytes:
                    table = tables[kind]
                else:
                    table = None
            if table is not None:
                index = table.get(value)
                if index is not None:
                    append(answers[index])
                    stop = 0  # A hit keeps the table active through the block.
                    continue
                table[value] = len(answers)
            append(finish(value))

            if len(answers) == stop:
                if stop != span:
                    answers.extend(map(finish, values))
                    break
                # No hits yet. Finish a stretch directly, then check again.
                from itertools import islice
                end = stop + size // 3
                answers.extend(map(finish, islice(values, end - stop)))
                if len(answers) != end:
                    raise RuntimeError("callback raised StopIteration")
                stop = end + span

    # A map can absorb StopIteration from either stage.
    if len(answers) != size:
        raise RuntimeError("callback raised StopIteration")
    return answers


def _block(prepare, finish, items):
    keys = _raw_keys(items) if len(items) >= 16 else None
    if keys is None:
        return _pipeline(prepare, finish, items)
    from operator import itemgetter

    # Replace only the values. Dictionary iteration follows first occurrence.
    answers = _pipeline(prepare, finish, keys)
    keys.update(zip(keys, answers))
    return itemgetter(*items)(keys)


def run(prepare, finish, items):
    try:
        if len(items) <= 4096:
            return tuple(_block(prepare, finish, items))
        output = []
        for start in range(0, len(items), 4096):
            output.extend(_block(prepare, finish, items[start:start + 4096]))
        return tuple(output)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
