"""Promote verified hits from direct-mapped tables during a two-stage map."""


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        answer = tuple(map(finish, map(prepare, items)))
        if len(answer) != n:
            raise RuntimeError("callback raised StopIteration")
        return answer

    # Original keys already live in items. An index identifies both the
    # original key and its completed result. Only the second table needs keys.
    width = 61 if n < 256 else (509 if n < 2048 else 2039)
    sources = [-1] * width
    keys = [None] * width
    positions = [-1] * width
    # Only an exact, eligible table hit can enable either hot entry.
    source_type = middle_type = None
    source_key = source_result = None
    middle_key = middle_result = None
    results = []
    emit = results.append
    start = retry_source = 0
    gap = 32

    try:
        while start < n:
            stop = min(start + 16, n)
            check_source = start >= retry_source or stop == n
            source_hit = middle_hit = False
            for i in range(start, stop):
                item = items[i]
                if check_source:
                    kind = type(item)
                    if kind is source_type and source_key == item:
                        emit(source_result)
                        source_hit = True
                        continue
                    if kind is int or kind is str or kind is bytes:
                        slot = hash(item) % width
                        j = sources[slot]
                        if j >= 0:
                            prior = items[j]
                            if type(prior) is kind and prior == item:
                                source_type = kind
                                source_key = prior
                                source_result = results[j]
                                emit(source_result)
                                source_hit = True
                                continue
                        sources[slot] = i

                value = prepare(item)
                kind = type(value)
                if kind is middle_type and middle_key == value:
                    emit(middle_result)
                    middle_hit = True
                    continue
                if kind is int or kind is str or kind is bytes:
                    slot = hash(value) % width
                    prior = keys[slot]
                    if type(prior) is kind and prior == value:
                        middle_type = kind
                        middle_key = prior
                        middle_result = results[positions[slot]]
                        emit(middle_result)
                        middle_hit = True
                        continue
                    keys[slot] = value
                    positions[slot] = i
                emit(finish(value))

            start = stop
            if source_hit or middle_hit:
                gap = 32
                if check_source and not source_hit:
                    # Sharing after prepare need not imply repeated inputs.
                    retry_source = start + 96
                continue

            # After a miss-only window, switch temporarily to direct mapping.
            # Keep both tables and reserve a final window for late repeats.
            retry_source = start
            stop = min(n - 16, start + gap)
            if stop > start:
                results.extend(map(finish, map(prepare, items[start:stop])))
                if len(results) != stop:
                    raise RuntimeError("callback raised StopIteration")
                start = stop
                gap = min(256, gap * 2)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(results)
