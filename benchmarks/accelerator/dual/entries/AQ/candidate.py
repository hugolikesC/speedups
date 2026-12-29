"""Share complete conversions when inputs recur, or just their final stage."""


def _source_hint(items):
    # Sample both a contiguous prefix and positions spread over the rest.
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return 0
    n = len(items)
    width = min(128, int(n ** 0.5))
    sample = items[:width] + items[width::n // width]
    for x in sample:
        if type(x) is not kind:
            return 0
    distinct = len(set(sample))
    if len(sample) - distinct < 3:
        return 0
    for x in items:
        if type(x) is not kind:
            return 0
    return distinct


def _pipeline(prepare, finish, source):
    n = len(source)
    pending = map(prepare, source)
    if n < 16:
        answers = tuple(map(finish, pending))
    else:
        tables = {int: {}, str: {}, bytes: {}}
        current = table = None
        misses = 0
        budget = min(256, 2 * int(n ** 0.5))
        threshold = budget + 3
        answers = []
        append = answers.append
        for value in pending:
            t = type(value)
            if t is not current:
                current = t
                table = tables[t] if t is int or t is str or t is bytes else None
            if table is not None:
                position = table.get(value)
                if position is not None:
                    append(answers[position])
                    continue
                if misses < 4096:
                    table[value] = len(answers)
            append(finish(value))
            misses += 1
            if misses == budget and len(answers) < threshold:
                # Give long jobs another chance to reuse the first keys.
                middle = n // 2
                if 8 * len(answers) >= middle:
                    answers.extend(map(finish, pending))
                    break
                from itertools import islice
                answers.extend(map(finish, islice(pending, middle - len(answers))))
                if len(answers) != middle:
                    raise RuntimeError("callback raised StopIteration")
                budget += 32
                threshold = middle + 32 + 3
    if len(answers) != n:
        raise RuntimeError("callback raised StopIteration")
    return tuple(answers)


def _by_source(prepare, finish, items):
    known = {}
    output = []
    for start in range(0, len(items), 2048):
        part = items[start:start + 2048]
        if known and part[0] in known:
            # Only the dictionary lookup can miss here. Callbacks run below.
            try:
                block = tuple(map(known.__getitem__, part))
            except KeyError:
                pass
            else:
                output.extend(block)
                continue
        if len(known) + len(part) > 4096:
            known.clear()
        fresh = dict.fromkeys(part)
        if known:
            fresh = [x for x in fresh if x not in known]
        results = _pipeline(prepare, finish, fresh)
        known.update(zip(fresh, results))
        output.extend(map(known.__getitem__, part))
    return tuple(output)


def run(prepare, finish, items):
    try:
        if len(items) >= 16:
            hint = _source_hint(items)
            if hint:
                if hint == 1 and items.count(items[0]) == len(items):
                    return (finish(prepare(items[0])),) * len(items)
                return _by_source(prepare, finish, items)
        return _pipeline(prepare, finish, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
