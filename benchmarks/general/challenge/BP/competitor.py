"""Byte remapping with range certificates and a selective search anchor."""


def _band(data, exact):
    # Round the prefix's range outwards. Delete the entire range from the
    # original to certify that the remaining support really is outside it.
    if len(data) <= 256:
        return bytes(set(data))
    sample = data[:64]
    lo, hi = min(sample) & ~7, (max(sample) | 7) + 1
    band = bytes(range(lo, hi))
    rest = data.translate(None, band) if hi - lo < 256 else b""
    if exact:
        band = bytes(code for code in band if code in data)
    if rest:
        band += bytes(set(rest))
    return band


def _cover(path, tables, data):
    # Mapping distributes over set union. Move support through the path,
    # avoiding any path passes over the full manifest.
    codes = _band(data, True)
    for step in path:
        codes = codes.translate(step)
    return tuple(bytes(sorted(set(codes.translate(table)))) for table in tables)


def _render(path, tables, data):
    if len(data) <= 1024 or len(tables) <= 2:
        if path is not None:
            data = data.translate(path)
        return tuple(map(data.translate, tables))

    codes = _band(data, False)
    if path is not None:
        codes = codes.translate(path)
    memo = {}
    result = []
    for table in tables:
        key = codes.translate(table)
        image = memo.get(key)
        if image is None:
            # Compose only for the first output with this projection.
            effective = table if path is None else path.translate(table)
            image = memo[key] = data.translate(effective)
        result.append(image)
    return tuple(result)


def _anchored(data, query, tables):
    # Find the plausible starts before transforming any full buffers.
    first = query[0]
    stop = len(data) - len(query) + 1
    i = data.find(first, 0, stop)
    pending = []
    default = -1
    while i >= 0:
        if data.startswith(query, i):
            default = i
            break
        if len(pending) == 8:
            return None
        pending.append((i, data[i:i + len(query)]))
        i = data.find(first, i + 1, stop)

    # A different input code may become the first code under a lossy map.
    # Refuse the shortcut unless every map rules that out.
    for table in tables:
        if table.count(table[first]) != 1:
            return None
    if not pending:
        return (default,) * len(tables)
    if len(pending) == 1:
        i, part = pending[0]
        unequal = [(x, y) for x, y in zip(part, query) if x != y]
        if len(unequal) == 1:
            x, y = unequal[0]
            return tuple(i if t[x] == t[y] else default for t in tables)

    result = []
    for table in tables:
        wanted = query.translate(table)
        for i, part in pending:
            if part.translate(table) == wanted:
                result.append(i)
                break
        else:
            result.append(default)
    return tuple(result)


def _search(data, query, tables):
    if len(data) <= 512 or len(tables) < 3:
        return tuple(data.translate(t).find(query.translate(t)) for t in tables)
    if len(query) <= 128:
        answer = _anchored(data, query, tables)
        if answer is not None:
            return answer

    # Include query-only codes. Extra codes may split equivalent groups,
    # but equal keys always imply identical operands.
    codes = _band(data, False) + bytes(set(query))
    memo = {}
    result = []
    for table in tables:
        key = codes.translate(table)
        index = memo.get(key)
        if index is None:
            if key == codes:
                index = data.find(query)
            else:
                index = data.translate(table).find(query.translate(table))
            memo[key] = index
        result.append(index)
    return tuple(result)


def competitor(payload):
    kind, path, tables, data, query = payload
    if kind == "search":
        if not query:
            return (0,) * len(tables)
        if len(query) > len(data):
            return (-1,) * len(tables)
    elif not data:
        return (b"",) * len(tables)
    if kind == "cover":
        return _cover(path, tables, data)

    combined = None
    if path:
        if len(data) + len(query) <= 256:
            for step in path:
                data = data.translate(step)
                if query:
                    query = query.translate(step)
        else:
            combined = path[0]
            for step in path[1:]:
                combined = combined.translate(step)
    if kind == "render":
        return _render(combined, tables, data)
    if combined is not None:
        data = data.translate(combined)
        query = query.translate(combined)
    return _search(data, query, tables)
