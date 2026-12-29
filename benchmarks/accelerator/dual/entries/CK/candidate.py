"""Switch between two levels of exact reuse and guarded nested maps."""


def run(prepare, finish, items):
    try:
        if len(items) < 8:
            result = tuple(map(finish, map(prepare, items)))
        else:
            result = _process(prepare, finish, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    # A callback inside map can terminate iteration without raising here.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _process(prepare, finish, items):
    first = items[0]
    kind = type(first)
    if kind is int or kind is str or kind is bytes:
        if type(items[-1]) is kind and items[-1] == first:
            for x in items:
                if type(x) is not kind or x != first:
                    break
            else:
                return (finish(prepare(first)),) * len(items)

    # Both tables hold output positions. Replies need no sentinel or key tests.
    raw, ready = {}, {}
    raw_type = ready_type = None
    output = []
    append = output.append
    width, gap = 8, 31
    middle_only = False
    n = len(items)
    while len(output) < n:
        start = len(output)
        stop = min(n, start + width)
        block = items[start:stop]
        size = len(block)
        prepared = size if middle_only else 0
        finished = 0
        stream = map(prepare, block) if middle_only else block
        for key in stream:
            if not middle_only:
                kind = type(key)
                if kind is not raw_type and (kind is int or kind is str or kind is bytes):
                    raw.clear()
                    raw_type = kind
                if kind is raw_type:
                    pos = raw.get(key)
                    if pos is not None:
                        append(output[pos])
                        continue
                    if len(raw) == 4096:
                        raw.clear()
                    raw[key] = len(output)
                key = prepare(key)
                prepared += 1

            kind = type(key)
            if kind is not ready_type and (kind is int or kind is str or kind is bytes):
                ready.clear()
                ready_type = kind
            if kind is ready_type:
                pos = ready.get(key)
                if pos is not None:
                    append(output[pos])
                    continue
                if len(ready) == 4096:
                    ready.clear()
                ready[key] = len(output)
            append(finish(key))
            finished += 1

        if len(output) != stop or stop == n:
            break
        # Every avoided finish accounts for one answered position.
        if 8 * (size - finished) >= size:
            # Occasionally check the inputs again during sustained finish reuse.
            if middle_only and width == 512:
                middle_only, width = False, 8
            else:
                middle_only = prepared == size
                width = min(512, width * 4)
            gap = 31
        elif type(items[stop]) is raw_type and items[stop] in raw:
            # Do not enter a direct stretch at a known input hit.
            middle_only, width, gap = False, 8, 31
        else:
            end = min(n, stop + gap)
            output.extend(map(finish, map(prepare, items[stop:end])))
            if len(output) != end:
                break
            gap = min(511, 2 * gap + 1)
            middle_only, width = False, 8
    return tuple(output)
