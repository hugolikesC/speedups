"""Single-call reuse at both boundaries of an ordered two-stage map."""


def _track_inputs(items):
    # A short prefix and a sparse grid witness every period up to capacity.
    n = len(items)
    if n < 16:
        return True
    step = min(64, 1 << (n.bit_length() // 2))
    sample = items[:step] + items[step:min(n - 1, 4097):step] + items[-1:]
    kind = type(sample[0])
    for item in sample:
        if type(item) is not kind:
            return True
    if kind is int or kind is str or kind is bytes:
        return len(set(sample)) < len(sample)
    return False


def _lane(kind, tables):
    if kind is int:
        return tables[0]
    if kind is str:
        return tables[1]
    if kind is bytes:
        return tables[2]
    return None


def run(prepare, finish, items):
    """Return the completed tuple, preserving callback order on misses."""
    if not items:
        return ()
    try:
        if len(items) == 1:
            return (finish(prepare(items[0])),)

        sources = ({}, {}, {}) if _track_inputs(items) else None
        prepared = ({}, {}, {})
        # Each stage pins its first keys and keeps the most recent miss.
        raw_free = mid_free = 4095
        raw_kind = mid_kind = None
        raw_last_kind = mid_last_kind = None
        missing = object()
        output = []
        append = output.append

        for item in items:
            if sources is not None:
                kind = type(item)
                if kind is raw_last_kind and item == raw_last:
                    append(raw_last_answer)
                    continue
                if kind is not raw_kind:
                    raw_kind = kind
                    raw = _lane(kind, sources)
                    if raw is not None:
                        raw_get = raw.get
                if raw is not None:
                    answer = raw_get(item, missing)
                    if answer is not missing:
                        append(answer)
                        continue

            key = prepare(item)
            kind = type(key)
            if kind is mid_last_kind and key == mid_last:
                answer = mid_last_answer
            else:
                if kind is not mid_kind:
                    mid_kind = kind
                    mid = _lane(kind, prepared)
                    if mid is not None:
                        mid_get = mid.get
                if mid is None:
                    answer = finish(key)
                else:
                    answer = mid_get(key, missing)
                    if answer is missing:
                        answer = finish(key)
                        mid_last_kind = kind
                        mid_last = key
                        mid_last_answer = answer
                        if mid_free:
                            mid[key] = answer
                            mid_free -= 1

            if sources is not None and raw is not None:
                raw_last_kind = raw_kind
                raw_last = item
                raw_last_answer = answer
                if raw_free:
                    raw[item] = answer
                    raw_free -= 1
            append(answer)
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
