"""Reuse repeated inputs and intermediate values while preserving call order."""


def _group(items):
    # Inspect only a small spread of positions before paying for a full scan.
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    sample = items[::max(4, len(items) // 32)]
    for x in sample:
        if type(x) is not kind:
            return None
    if len(set(sample)) == len(sample):
        return None
    for x in items:
        if type(x) is not kind:
            return None
    keys = dict.fromkeys(items)
    return keys if 8 * len(keys) <= 7 * len(items) else None


def _resolve(finish, prepared, size):
    # Consume a short prefix for real, resolving each result before advancing.
    width = min(96, 8 + size // 16)
    kind = None
    positions = {}
    values = []
    hits = 0
    for i in range(width):
        value = next(prepared)
        cls = type(value)
        if kind is None and (cls is int or cls is str or cls is bytes):
            kind = cls
        if cls is kind:
            pos = positions.get(value)
            if pos is not None:
                values.append(values[pos])
                hits += 1
                continue
            positions[value] = i
        values.append(finish(value))

    if hits * 16 < width:
        values.extend(map(finish, prepared))
        return tuple(values)

    # A constant prefix needs only a guarded equality test until it changes.
    if hits == width - 1:
        anchor = next(iter(positions))
        answer = values[0]
        for value in prepared:
            if type(value) is kind and value == anchor:
                values.append(answer)
                continue
            if type(value) is kind:
                positions[value] = len(values)
            values.append(finish(value))
            break
        else:
            return tuple(values)

    locate = positions.get
    for value in prepared:
        if type(value) is kind:
            pos = locate(value)
            if pos is not None:
                values.append(values[pos])
                continue
            positions[value] = len(values)
        values.append(finish(value))
    return tuple(values)


def _block(prepare, finish, items):
    keys = _group(items) if len(items) >= 32 else None
    work = items if keys is None else keys
    prepared = map(prepare, work)
    if len(work) < 24:
        values = tuple(map(finish, prepared))
    else:
        values = _resolve(finish, prepared, len(work))
    # A StopIteration inside either map can look like normal exhaustion.
    if len(values) != len(work):
        raise RuntimeError("callback raised StopIteration")
    if keys is None:
        return values
    if len(keys) == 1:
        return values * len(items)
    # Replace only dictionary values, preserving key order and size.
    keys.update(zip(keys, values))
    return tuple(map(keys.__getitem__, items))


def run(prepare, finish, items):
    try:
        if len(items) <= 4096:
            return _block(prepare, finish, items)
        out = []
        for i in range(0, len(items), 4096):
            out.extend(_block(prepare, finish, items[i:i + 4096]))
        return tuple(out)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
