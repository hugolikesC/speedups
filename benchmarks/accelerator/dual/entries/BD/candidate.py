"""Keep one index into completed answers, chosen while producing a prefix."""


def _kind(value):
    cls = type(value)
    if cls is int or cls is str or cls is bytes:
        return cls
    return None


def _prefix(prepare, finish, stream, out, count):
    inputs, prepared = {}, {}
    raw_kind = mid_kind = None
    raw_hits = mid_hits = 0
    append = out.append
    for pos in range(count):
        item = next(stream)
        if raw_kind is None:
            raw_kind = _kind(item)
        if type(item) is raw_kind:
            prior = inputs.setdefault(item, pos)
            if prior != pos:
                append(out[prior])
                raw_hits += 1
                continue
        value = prepare(item)
        if mid_kind is None:
            mid_kind = _kind(value)
        if type(value) is mid_kind:
            prior = prepared.setdefault(value, pos)
            if prior != pos:
                append(out[prior])
                mid_hits += 1
                continue
        append(finish(value))

    # Keep only the more frequent source of hits. An input hit skips both calls.
    if max(raw_hits, mid_hits) < max(1, count // 8):
        return None, None, False
    if raw_hits >= mid_hits:
        return inputs, raw_kind, True
    return prepared, mid_kind, False


def run(prepare, finish, items):
    size = len(items)
    if size == 0:
        return ()
    try:
        if size == 1:
            return (finish(prepare(items[0])),)
        if size < 16:
            result = tuple(map(finish, map(prepare, items)))
        else:
            stream = iter(items)
            out = []
            count = min(128, 4 + size // 8)
            index, kind, at_input = _prefix(prepare, finish, stream, out, count)
            if index is None:
                out.extend(map(finish, map(prepare, stream)))
            else:
                append = out.append
                keys = stream if at_input else map(prepare, stream)
                for key in keys:
                    if type(key) is kind:
                        # Store positions only on misses. No user value is a sentinel.
                        prior = index.get(key)
                        if prior is not None:
                            append(out[prior])
                            continue
                        if len(index) == 256:
                            index.clear()
                        index[key] = len(out)
                    append(finish(prepare(key) if at_input else key))
                del index
            result = tuple(out)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    # A callback raising StopIteration in map ends that map early.
    if len(result) != size:
        raise RuntimeError("callback raised StopIteration")
    return result
