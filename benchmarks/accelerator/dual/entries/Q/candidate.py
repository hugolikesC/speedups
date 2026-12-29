"""Use type-specific dictionaries while observed repeats justify them."""


def _group_inputs(items):
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    n = len(items)
    sample = items[::(n + 31) // 32]
    for key in sample:
        if type(key) is not kind:
            return False
    m = len(sample)
    if 2 * n * (m - len(set(sample))) < m * m:
        return False
    # Only homogeneous primitive inputs can share a single dictionary.
    for key in items:
        if type(key) is not kind:
            return False
    return True


def _evaluate(prepare, finish, keys):
    n = len(keys)
    stream = map(prepare, keys)
    if n < 32:
        result = tuple(map(finish, stream))
    else:
        output = []
        tables = {}
        active = None
        ineligible = 0
        gap = 0
        sample = 1 << ((n.bit_length() + 1) // 2)
        for observed in (sample // 2, sample, 4 * sample, n):
            end = min(n, observed + gap)
            for i in range(len(output), end):
                value = next(stream)
                kind = type(value)
                if kind is not active:
                    if kind is not int and kind is not str and kind is not bytes:
                        ineligible += 1
                        output.append(finish(value))
                        continue
                    active = kind
                    table = tables.get(kind)
                    if table is None:
                        tables[kind] = table = {}
                # Only internal positions are compared, never callback results.
                first = table.setdefault(value, i)
                output.append(finish(value) if first == i else output[first])

            if end == n:
                break
            hits = observed - ineligible - sum(map(len, tables.values()))
            if observed < sample:
                # A run of new keys may recur later. Spend the rest of the
                # same observation budget in another region of a long job.
                if not hits and n >= 512:
                    from itertools import islice
                    gap = n // 4 - end
                    output.extend(map(finish, islice(stream, gap)))
                    if len(output) != end + gap:
                        raise RuntimeError("callback raised StopIteration")
            elif 2 * n * hits < observed * observed:
                output.extend(map(finish, stream))
                break
        result = tuple(output)
    # Either callback can terminate a map iterator prematurely.
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(prepare, finish, items):
    if len(items) < 32 or not _group_inputs(items):
        return _evaluate(prepare, finish, items)
    # Insertion order preserves the first occurrence of every input.
    distinct = dict.fromkeys(items)
    values = _evaluate(prepare, finish, distinct)
    distinct.update(zip(distinct, values))
    return tuple(map(distinct.__getitem__, items))


def run(prepare, finish, items):
    try:
        if len(items) <= 4096:
            return _block(prepare, finish, items)
        result = []
        for start in range(0, len(items), 4096):
            result.extend(_block(prepare, finish, items[start:start + 4096]))
        return tuple(result)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
