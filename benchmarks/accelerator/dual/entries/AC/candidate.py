"""Two-stage mapping with bounded reuse and adaptive sampling."""


def _kind(value):
    t = type(value)
    if t is int or t is str or t is bytes:
        return t
    return None


def run(prepare, finish, items):
    n = len(items)
    if n <= 24:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    append = out.append
    first, second = {}, {}
    source_slot, middle_slot = first.setdefault, second.setdefault
    source_type = middle_type = None
    stride = 96
    start = 0
    try:
        while start < n:
            # Reserve space for the observation and its possible continuation.
            limit = 2048 - min(192, n - start)
            if len(first) > limit:
                first.clear()
                source_type = None
            if len(second) > limit:
                second.clear()
                middle_type = None
            old_first, old_second = len(first), len(second)
            hits_first = hits_second = 0
            split = min(start + 24, n)
            for i in range(start, split):
                item = items[i]
                if source_type is None:
                    source_type = _kind(item)
                if type(item) is source_type and (j := source_slot(item, i)) < i:
                    append(out[j])
                    hits_first += 1
                    continue
                value = prepare(item)
                if middle_type is None:
                    middle_type = _kind(value)
                if type(value) is middle_type and (j := middle_slot(value, i)) < i:
                    append(out[j])
                    hits_second += 1
                    continue
                append(finish(value))

            if split == n:
                break
            use_first = hits_first >= 2
            use_second = hits_second >= 2
            if not use_first and (len(first) >= 96 or len(first) == old_first):
                first.clear()
                source_type = None
            if not use_second and (len(second) >= 96 or len(second) == old_second):
                second.clear()
                middle_type = None

            if not (use_first or use_second):
                if hits_first or hits_second:
                    stride = 96
                # Nested map resolves each finish before pulling another item.
                stop = min(start + stride, n)
                out.extend(map(finish, map(prepare, items[split:stop])))
                if len(out) != stop:
                    raise RuntimeError("callback raised StopIteration")
                stride = min(768, stride * 2)
            else:
                stop = min(start + 192, n)
                stride = 96
                if not use_first:
                    # Distinct sources can still share their final operation.
                    for i in range(split, stop):
                        value = prepare(items[i])
                        j = middle_slot(value, i) if type(value) is middle_type else i
                        append(out[j] if j < i else finish(value))
                else:
                    for i in range(split, stop):
                        item = items[i]
                        if type(item) is source_type and (j := source_slot(item, i)) < i:
                            append(out[j])
                            continue
                        value = prepare(item)
                        if use_second and type(value) is middle_type:
                            j = middle_slot(value, i)
                            if j < i:
                                append(out[j])
                                continue
                        append(finish(value))
            start = stop
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
