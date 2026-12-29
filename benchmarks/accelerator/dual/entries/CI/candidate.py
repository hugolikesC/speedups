"""Resolve a pair of pure functions in order with bounded local reuse."""


def _common_inputs(sample):
    kind = type(sample[0])
    if kind is not int and kind is not str and kind is not bytes:
        return False
    for item in sample:
        if type(item) is not kind:
            return False
    return 4 * len(set(sample)) <= 3 * len(sample)


def _tail(out, keys, raw, prepare, finish):
    values = map(prepare, keys) if raw else keys
    out.extend(map(finish, values))
    return tuple(out)


def _pair(prepare, finish):
    # Only entered on a raw miss. A type tag keeps bytes and text separate.
    saved = {}

    def apply(item):
        value = prepare(item)
        kind = type(value)
        if kind is not int and kind is not str and kind is not bytes:
            return finish(value)
        tag = (kind, value)
        if tag in saved:
            return saved[tag]
        if len(saved) == 4096:
            saved.clear()
        answer = finish(value)
        saved[tag] = answer
        return answer
    return apply


def _resolve(prepare, finish, items, width):
    raw = _common_inputs(items[:width])
    keys = iter(items) if raw else map(prepare, items)
    apply = _pair(prepare, finish) if raw else finish
    key = next(keys)
    kind = type(key)
    out = [apply(key)]
    if kind is not int and kind is not str and kind is not bytes:
        return _tail(out, keys, raw, prepare, finish)

    # These are actual replies. Each key is resolved before the next read.
    cache = {key: out[0]}
    for _ in range(1, width):
        key = next(keys)
        if type(key) is not kind:
            out.append(apply(key))
            return _tail(out, keys, raw, prepare, finish)
        if key in cache:
            out.append(cache[key])
        else:
            answer = apply(key)
            cache[key] = answer
            out.append(answer)
    if len(cache) > width - 2:
        return _tail(out, keys, raw, prepare, finish)

    # Check traffic only on misses. The hit path needs one dictionary read.
    last = remaining = width
    for key in keys:
        if type(key) is not kind:
            out.append(apply(key))
            return _tail(out, keys, raw, prepare, finish)
        try:
            out.append(cache[key])
            continue
        except KeyError:
            pass
        answer = apply(key)
        if len(cache) == 4096:
            cache.clear()
        cache[key] = answer
        out.append(answer)
        remaining -= 1
        if remaining == 0:
            if len(out) - last < width + 2:
                return _tail(out, keys, raw, prepare, finish)
            remaining = width
            last = len(out)
    return tuple(out)


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        result = tuple(map(finish, map(prepare, items)))
    else:
        width = min(192, int((2 * n) ** 0.5))
        try:
            result = _resolve(prepare, finish, items, width)
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc

    # A callback can terminate map early. No stream is resumed after it ends.
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result
