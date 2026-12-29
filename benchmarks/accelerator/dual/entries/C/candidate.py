"""Map two pure stages, remembering intermediate results within one job."""


def run(prepare, finish, items):
    size = len(items)
    prepared = map(prepare, items)
    if size < 24:
        result = tuple(map(finish, prepared))
        if len(result) != size:
            raise RuntimeError("callback raised StopIteration")
        return result

    from itertools import islice

    output = []
    emit = output.append
    positions = {}
    locate = positions.get
    family = last = answer = None
    width = 8
    gap = 32

    try:
        while len(output) < size:
            span = min(width, size - len(output))
            end = len(output) + span
            misses = 0
            for key in islice(prepared, span):
                kind = type(key)
                if kind is family:
                    if key == last:
                        emit(answer)
                        continue
                    index = locate(key)
                    if index is not None:
                        last = key
                        answer = output[index]
                        emit(answer)
                        continue
                elif kind is int or kind is str or kind is bytes:
                    # Keep a single type in the dictionary, even under -bb.
                    family = kind
                    positions.clear()
                else:
                    emit(finish(key))
                    misses += 1
                    continue

                answer = finish(key)
                misses += 1
                if len(positions) == 4096:
                    positions.clear()
                positions[key] = len(output)
                last = key
                emit(answer)

            if len(output) != end:
                raise RuntimeError("callback raised StopIteration")
            if end == size:
                break
            if (span - misses) * 8 >= span:
                width = min(128, width * 4)
                gap = 32
                continue

            # Sparse repeats. Let the two built-in maps process a stretch.
            stop = min(end + gap, size)
            segment = prepared if stop == size else islice(prepared, gap)
            output.extend(map(finish, segment))
            if len(output) != stop:
                raise RuntimeError("callback raised StopIteration")
            width = 8
            gap = min(256, gap * 2)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
