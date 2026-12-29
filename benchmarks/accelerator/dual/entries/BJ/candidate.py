"""Bounded two-stage reuse with a single saved answer for short requests."""


def _kind(value):
    kind = type(value)
    if kind is int or kind is str or kind is bytes:
        return kind
    return None


def _input_keys(block, width):
    kind = _kind(block[0])
    if kind is None:
        return None
    sample = block[:width]
    for item in sample:
        if type(item) is not kind:
            return None
    if len(set(sample)) == len(sample):
        return None
    for item in block:
        if type(item) is not kind:
            return None
    return dict.fromkeys(block)


def _block(prepare, finish, block):
    # A square-root sample has a linear number of possible matching pairs.
    width = 1 << ((len(block).bit_length() + 2) // 2)
    keys = _input_keys(block, width)
    if keys is not None and len(keys) == 1:
        return (finish(prepare(block[0])),) * len(block)
    source = block if keys is None else keys
    stream = map(prepare, source)
    first = next(stream)
    answer = finish(first)
    results = [answer]
    kind = _kind(first)
    if kind is None:
        results.extend(map(finish, stream))
    else:
        table = {first: answer}
        for value in stream:
            if type(value) is not kind:
                answer = finish(value)
            elif value in table:
                answer = table[value]
            else:
                answer = finish(value)
                table[value] = answer
                if len(table) == width and len(results) + 1 == width:
                    results.append(answer)
                    results.extend(map(finish, stream))
                    break
            results.append(answer)
    # A callback raising StopIteration can truncate either map.
    if len(results) != len(source):
        raise RuntimeError("callback raised StopIteration")
    if keys is None:
        return tuple(results)
    keys.update(zip(keys, results))
    return tuple(map(keys.__getitem__, block))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n <= 8:
            raw = items[0]
            middle = prepare(raw)
            answer = finish(middle)
            if n == 1:
                return (answer,)
            raw_type = _kind(raw)
            if n == 2:
                item = items[1]
                if type(item) is raw_type and item == raw:
                    return answer, answer
                value = prepare(item)
                if type(value) is _kind(middle) and value == middle:
                    return answer, answer
                return answer, finish(value)
            middle_type = _kind(middle)
            results = [answer]
            for item in items[1:]:
                if type(item) is raw_type and item == raw:
                    results.append(answer)
                else:
                    value = prepare(item)
                    if type(value) is middle_type and value == middle:
                        results.append(answer)
                    else:
                        results.append(finish(value))
            return tuple(results)
        if n <= 4096:
            return _block(prepare, finish, items)
        results = []
        for start in range(0, n, 4096):
            results.extend(_block(prepare, finish, items[start:start + 4096]))
        return tuple(results)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
