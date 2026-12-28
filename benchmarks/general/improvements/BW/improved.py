"""Exact Boolean matching with verified hints and restricted fallback searches."""


def _codes(rules, events):
    watched = frozenset(rules)
    if len(watched) == 1:
        needle = b"|" + rules[0] + b"|"
        return tuple(frame.find(needle) >= 0 for _, frame in events)
    contains = watched.__contains__
    hints = {}
    get = hints.get
    out = []
    for source, frame in events:
        hint = get(source)
        if hint is not None:
            needle, offset = hint
            if offset is not None and frame.startswith(needle, offset):
                out.append(True)
                continue
            at = frame.find(needle)
            if at >= 0:
                if at >= 1024 or offset is not None:
                    hints[source] = needle, at
                out.append(True)
                continue
        field = next(filter(contains, frame.split(b"|")), None)
        if field is None:
            out.append(False)
        else:
            needle = b"|" + field + b"|"
            # Pay for a positional hint only on long records.
            offset = frame.find(needle) if len(frame) >= 1024 else None
            hints[source] = needle, offset
            out.append(True)
    return tuple(out)


def _stations(rules, events):
    first = rules[0]
    if len(rules) == 1:
        return tuple(first & need == need for _, need in events)
    hints = {}
    get = hints.get
    postings = [None] * 257
    limit = None
    out = []
    for source, need in events:
        covered = get(source, first) & need
        if covered == need:
            out.append(True)
            continue
        if limit is None:
            limit = max(map(int.bit_count, rules))
        if need.bit_count() > limit:
            out.append(False)
            continue

        # A missing requirement is compulsory and excludes the failed witness.
        pivot = (covered ^ need).bit_length()
        options = postings[pivot]
        if options is None:
            bit = 1 << (pivot - 1)
            options = postings[pivot] = tuple(filter(bit.__and__, rules))
        for cap in options:
            if cap & need == need:
                hints[source] = cap
                out.append(True)
                break
        else:
            out.append(False)
    return tuple(out)


def _owners(rules):
    """Give each pattern up to five distinct direct byte positions."""
    tables = tuple([None] * 256 for _ in range(8))
    a, b, c, d, e, f, g, h = tables
    residual = []
    for pattern in rules:
        i, j, k, l, m, n, o, p = pattern.to_bytes(8, "little")
        missing = 0
        if a[i] is None:
            a[i] = pattern
        else:
            missing += 1
        if b[j] is None:
            b[j] = pattern
        else:
            missing += 1
        if c[k] is None:
            c[k] = pattern
        else:
            missing += 1
        if d[l] is None:
            d[l] = pattern
        else:
            missing += 1
        if e[m] is None:
            e[m] = pattern
        else:
            missing += 1
        if missing and f[n] is None:
            f[n] = pattern
            missing -= 1
        if missing and g[o] is None:
            g[o] = pattern
            missing -= 1
        if missing and h[p] is None:
            h[p] = pattern
            missing -= 1
        if missing:
            residual.append(pattern)
    return tables, residual


def _unclaimed(tables, residual):
    """One packed set per byte value and position, only for unowned slots."""
    size = (len(residual) + 7) // 8
    rows = [[0] * 256 for _ in range(8)]
    used = []
    for index, pattern in enumerate(residual):
        byte, offset = divmod(index, 8)
        flag = 1 << offset
        for owner, row, value in zip(tables, rows, pattern.to_bytes(8, "little")):
            if owner[value] == pattern:
                continue
            bits = row[value]
            if not bits:
                bits = row[value] = bytearray(size)
                used.append((row, value))
            bits[byte] |= flag
    for row, value in used:
        row[value] = int.from_bytes(row[value], "little")
    return rows


def _survivor(image, raw, residual, rows):
    # Four changed pixels still leave four of eight bytes intact. None of
    # those agreements can be in a slot the surviving pattern already owns.
    one = two = three = four = 0
    for row, value in zip(rows, raw):
        mask = row[value]
        if mask:
            four |= three & mask
            three |= two & mask
            two |= one & mask
            one |= mask
    if not four:
        return None
    if four.bit_count() == len(residual):
        return _scan(image, residual)
    # Consume fixed-size groups so a dense answer does not repeatedly
    # copy a long integer to remove one bit at a time.
    packed = four.to_bytes((four.bit_length() + 7) // 8, "little")
    for byte, mask in enumerate(packed):
        while mask:
            low = mask & -mask
            pattern = residual[8 * byte + low.bit_length() - 1]
            if (pattern ^ image).bit_count() <= 4:
                return pattern
            mask ^= low
    return None


def _scan(image, patterns):
    for pattern in patterns:
        if (pattern ^ image).bit_count() <= 4:
            return pattern
    return None


def _marks(rules, events):
    first = rules[0]
    if len(rules) == 1:
        return tuple((first ^ image).bit_count() <= 4 for _, image in events)
    hints = {}
    get = hints.get
    tables = rows = None
    short = len(rules) < 5 or len(events) < 8
    cold = 0
    out = []
    for source, image in events:
        # After 16 consecutive misses let the complete index handle the
        # next 48 events alone. Keep refreshing hints for the next probe.
        if cold < 16 and (get(source, first) ^ image).bit_count() <= 4:
            cold = 0
            out.append(True)
            continue
        cold = (cold + 1) % 64
        if short:
            pattern = _scan(image, rules)
        else:
            if tables is None:
                tables, residual = _owners(rules)
                a, b = tables[:2]
                rest = tables[2:]
            pattern = a[image & 255]
            if pattern is None or (pattern ^ image).bit_count() > 4:
                raw = image.to_bytes(8, "little")
                pattern = b[raw[1]]
                if pattern is None or (pattern ^ image).bit_count() > 4:
                    for j, table in enumerate(rest, 2):
                        pattern = table[raw[j]]
                        if pattern is not None and (pattern ^ image).bit_count() <= 4:
                            break
                    else:
                        if len(residual) < 16:
                            pattern = _scan(image, residual)
                        else:
                            if rows is None:
                                rows = _unclaimed(tables, residual)
                            pattern = _survivor(image, raw, residual, rows)
        if pattern is None:
            out.append(False)
        else:
            hints[source] = pattern
            out.append(True)
    return tuple(out)


def improved(payload):
    kind, rules, events = payload
    if not events:
        return ()
    if not rules:
        return (False,) * len(events)
    if kind == "codes":
        return _codes(rules, events)
    if kind == "stations":
        return _stations(rules, events)
    return _marks(rules, events)
