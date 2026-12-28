"""Boolean rule matching with a bounded, untagged table of witnesses."""


def _codes(rules, events):
    watched = frozenset(rules)
    hints = [None] * 64
    out = []
    for source, frame in events:
        slot = source & 63
        needle = hints[slot]
        if needle is not None and frame.find(needle) >= 0:
            out.append(True)
            continue
        for code in frame.split(b"|"):
            if code in watched:
                hints[slot] = b"|" + code + b"|"
                out.append(True)
                break
        else:
            out.append(False)
    return tuple(out)


def _stations(rules, events):
    hints = [rules[0]] * 64
    by_top = {}
    out = []
    for source, need in events:
        slot = source & 63
        if hints[slot] & need == need:
            out.append(True)
            continue
        # A nonzero requirement forces its highest set bit. Zero already hit.
        top = need.bit_length()
        options = by_top.get(top)
        if options is None:
            bit = 1 << (top - 1)
            options = [cap for cap in rules if cap & bit]
            by_top[top] = options
        for cap in options:
            if cap & need == need:
                hints[slot] = cap
                out.append(True)
                break
        else:
            out.append(False)
    return tuple(out)


def _scatter(rules):
    # Single occupant per (byte position, value). A collision sends the
    # claimant to later byte positions without displacing earlier claims.
    tables = [[None] * 256 for _ in range(8)]
    spill = []
    for pattern in rules:
        left = 5
        for table, byte in zip(tables, pattern.to_bytes(8, "little")):
            if table[byte] is None:
                table[byte] = pattern
                left -= 1
                if left == 0:
                    break
        else:
            spill.append(pattern)
    return tables, spill


def _marks(rules, events):
    tables, spill = _scatter(rules)
    first, rest = tables[0], tables[1:]
    hints = [rules[0]] * 64
    out = []
    for source, image in events:
        slot = source & 63
        if (hints[slot] ^ image).bit_count() <= 4:
            out.append(True)
            continue
        pattern = first[image & 255]
        if pattern is None or (pattern ^ image).bit_count() > 4:
            for table, byte in zip(rest, image.to_bytes(8, "little")[1:]):
                pattern = table[byte]
                if pattern is not None and (pattern ^ image).bit_count() <= 4:
                    break
            else:
                # Four changed pixels cannot disturb all five positions.
                # Only references with fewer claims can still match here.
                for pattern in spill:
                    if (pattern ^ image).bit_count() <= 4:
                        break
                else:
                    out.append(False)
                    continue
        hints[slot] = pattern
        out.append(True)
    return tuple(out)


def competitor(payload):
    kind, rules, events = payload
    if not rules:
        return (False,) * len(events)
    if kind == "codes":
        return _codes(rules, events)
    if kind == "stations":
        return _stations(rules, events)
    return _marks(rules, events)
