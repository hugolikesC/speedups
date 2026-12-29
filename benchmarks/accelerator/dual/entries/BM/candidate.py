"""Two independent direct-mapped tables with short breaks on cold streams."""


def _direct(prepare, finish, items):
    results = tuple(map(finish, map(prepare, items)))
    # A callback raising StopIteration can silently terminate either map.
    if len(results) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return results


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return _direct(prepare, finish, items)

    width = min(257, 2 * n + 1)
    sources = [None] * width
    prepared = [None] * width
    source_results = [None] * width
    prepared_results = [None] * width
    output = []
    emit = output.append
    source_retry = prepared_retry = start = 0
    span = 32

    try:
        while start < n:
            use_source = start >= source_retry
            use_prepared = start >= prepared_retry
            if not use_source and not use_prepared:
                end = min(n, source_retry, prepared_retry)
                output.extend(_direct(prepare, finish, items[start:end]))
                start = end
                continue

            block = items[start:start + span]
            source_hits = prepared_hits = 0
            for item in block:
                i = -1
                if use_source:
                    kind = type(item)
                    if kind is int:
                        i = item % width
                    elif kind is str or kind is bytes:
                        i = hash(item) % width
                    if i >= 0 and type(sources[i]) is kind and sources[i] == item:
                        emit(source_results[i])
                        source_hits += 1
                        continue

                value = prepare(item)
                j = -1
                if use_prepared:
                    # Unlike sources, these keys may own new, large payloads.
                    kind = type(value)
                    if kind is int and value.bit_length() <= 8192:
                        j = value % width
                    elif (kind is str or kind is bytes) and len(value) <= 1024:
                        j = hash(value) % width
                if j >= 0 and type(prepared[j]) is kind and prepared[j] == value:
                    result = prepared_results[j]
                    prepared_hits += 1
                else:
                    result = finish(value)
                    if j >= 0:
                        prepared[j] = value
                        prepared_results[j] = result
                del value
                if i >= 0:
                    sources[i] = item
                    source_results[i] = result
                emit(result)

            # Count only the positions that actually reached each table.
            if use_source and 8 * source_hits < len(block):
                source_retry = start + 8 * span
            if use_prepared and 8 * prepared_hits < len(block) - source_hits:
                prepared_retry = start + 8 * span
            start += len(block)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
