"""Reuse the stage with more observed hits, with one lookup on the hot path."""

def _kind(value):
    cls = type(value)
    return cls if cls is int or cls is str or cls is bytes else None


def _fill(stream, evaluate, kind, memo, out, hot):
    # Survive misses cheaply until a run of hits justifies direct indexing.
    while True:
        if not hot:
            needed = 12
            for key in stream:
                if type(key) is not kind:
                    out.append(evaluate(key))
                elif key in memo:
                    out.append(memo[key])
                    needed -= 1
                    if not needed:
                        break
                else:
                    value = evaluate(key)
                    if len(memo) < 4096:
                        memo[key] = value
                    out.append(value)
                    needed = 12
            else:
                return
        budget = 16
        for key in stream:
            if type(key) is not kind:
                out.append(evaluate(key))
                continue
            try:
                out.append(memo[key])
            except KeyError:
                value = evaluate(key)
                if len(memo) < 4096:
                    memo[key] = value
                out.append(value)
                budget -= 1
                if not budget:
                    hot = False
                    break
        else:
            return


def run(prepare, finish, items):
    n = len(items)
    if n < 24:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    stream = iter(items)
    out, source, middle = [], {}, {}
    raw_kind, mid_kind = _kind(items[0]), None
    raw_hits = mid_hits = 0
    width = min(128, 8 + n // 32)
    try:
        for i in range(width):
            if i == width // 2 and n >= 256 and not (raw_hits or mid_hits):
                from itertools import islice
                # Space the two windows apart while doing the intervening work.
                out.extend(map(finish, map(prepare, islice(stream, n // 4 - i))))
                if len(out) != n // 4:
                    raise RuntimeError("callback raised StopIteration")
            item = next(stream)
            if type(item) is raw_kind and item in source:
                raw_hits += 1
                out.append(source[item])
                continue
            key = prepare(item)
            if mid_kind is None:
                mid_kind = _kind(key)
            if type(key) is mid_kind and key in middle:
                mid_hits += 1
                value = middle[key]
            else:
                value = finish(key)
                if type(key) is mid_kind:
                    middle[key] = value
            if type(item) is raw_kind:
                source[item] = value
            out.append(value)

        if raw_hits and raw_hits >= mid_hits:
            def both(item):
                key = prepare(item)
                if mid_hits and type(key) is mid_kind and key in middle:
                    return middle[key]
                return finish(key)
            _fill(stream, both, raw_kind, source, out, 2 * raw_hits >= width)
        elif mid_hits:
            _fill(map(prepare, stream), finish, mid_kind, middle, out,
                  2 * mid_hits >= width - raw_hits)
        else:
            out.extend(map(finish, map(prepare, stream)))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    if len(out) != n:
        raise RuntimeError("callback raised StopIteration")
    return tuple(out)
