"""Choose input and intermediate reuse separately within bounded pages."""


def _eligible(kind):
    return kind is int or kind is str or kind is bytes


def _resolve(prepare, finish, keys):
    size = len(keys)
    stream = map(prepare, keys)
    if size < 16:
        answers = tuple(map(finish, stream))
    else:
        first = next(stream)
        answers = [finish(first)]
        kind = type(first)
        repeated = False
        if _eligible(kind):
            positions = {first: 0}  # Indices keep opaque answers out of all tests.
            # Every observation resolves a requested output immediately.
            for i in range(1, 1 + int(size ** 0.5)):
                key = next(stream)
                if type(key) is kind:
                    j = positions.setdefault(key, i)
                    if j != i:
                        repeated = True
                        answers.append(answers[j])
                        continue
                answers.append(finish(key))

        if not repeated:
            answers.extend(map(finish, stream))
        elif len(positions) == 1:
            # Compare with one known key without hashing every fresh copy.
            answer = answers[0]
            for key in stream:
                if type(key) is kind and key == first:
                    answers.append(answer)
                else:
                    if type(key) is kind:
                        positions[key] = len(answers)
                    answers.append(finish(key))
                    break
            else:
                repeated = False  # Never resume an exhausted callback map.
        if repeated:
            for key in stream:
                if type(key) is kind:
                    j = positions.get(key)
                    if j is not None:
                        answers.append(answers[j])
                        continue
                    positions[key] = len(answers)
                answers.append(finish(key))

    # A callback can terminate map early even though the input has more keys.
    if len(answers) != size:
        raise RuntimeError("callback raised StopIteration")
    return tuple(answers)


def _page(prepare, finish, items):
    size = len(items)
    if size >= 16:
        kind = type(items[0])
        if _eligible(kind):
            stride = int(size ** 0.5)
            sample = items[:stride] + items[stride::stride]
            if all(type(x) is kind for x in sample) and len(set(sample)) < len(sample):
                for x in items:
                    if type(x) is not kind:
                        return _resolve(prepare, finish, items)
                keys = dict.fromkeys(items)
                if 8 * len(keys) <= 7 * size:
                    values = _resolve(prepare, finish, keys)
                    if len(keys) == 1:
                        return values * size
                    keys.update(zip(keys, values))
                    return tuple(map(keys.__getitem__, items))
    return _resolve(prepare, finish, items)


def run(prepare, finish, items):
    try:
        size = len(items)
        if size > 1:
            first = items[0]
            kind = type(first)
            if _eligible(kind) and type(items[-1]) is kind and items[-1] == first:
                for item in items:
                    if type(item) is not kind or item != first:
                        break
                else:
                    return (finish(prepare(first)),) * size

        if size < 16:
            return _resolve(prepare, finish, items)
        if size <= 4096:
            return _page(prepare, finish, items)
        answers = []
        for start in range(0, size, 4096):
            answers.extend(_page(prepare, finish, items[start:start + 4096]))
        return tuple(answers)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
