"""Priority-ordered rule matching with high bits first and fused result handling."""


def _initial(sizes, rules):
    # Bin requirements in reverse priority. For each possible field value,
    # every requirement in an earlier or later bin disqualifies that rule.
    bins = [[0] * size for size in sizes]
    for i, (tests, _) in enumerate(reversed(rules)):
        bit = 1 << i
        for col, value in tests:
            bins[col][value] |= bit

    full = (1 << len(rules)) - 1
    active = {}
    for col, row in enumerate(bins):
        if not any(row):
            continue
        prefix = []
        seen = 0
        for bits in row:
            prefix.append(seen)
            seen |= bits
        seen = 0
        for j in reversed(range(len(row))):
            prefix[j] = full ^ (prefix[j] | seen)
            seen |= row[j]
        active[col] = prefix
    return active


def _replace(index, sizes, count, pos, remove, insert):
    # The less significant suffix stays in place. Initialize the new band
    # to wildcards, then subtract each equality's bit from all other values.
    added = len(insert)
    offset = count - pos - remove
    fill = ((1 << added) - 1) << offset
    if added == remove:
        for col, row in index.items():
            index[col] = [bits | fill for bits in row]
    else:
        low = (1 << offset) - 1
        old = offset + remove
        new = offset + added
        for col, row in index.items():
            index[col] = [(bits & low) | fill | ((bits >> old) << new)
                          for bits in row]

    full = (1 << (count - remove + added)) - 1
    for i, (tests, _) in enumerate(reversed(insert), offset):
        keep = full ^ (1 << i)
        for col, value in tests:
            row = index.get(col)
            if row is None:
                row = [full] * sizes[col]
            revised = [bits & keep for bits in row]
            revised[value] = row[value]
            index[col] = revised


def _matcher(index, count):
    # Unroll short conjunctions. Repeating a mask to fill a lane is exact.
    pairs = tuple(index.items())
    n = len(pairs)
    if n == 0:
        all_rules = (1 << count) - 1
        return lambda fields: all_rules
    if n == 1:
        i, a = pairs[0]
        return lambda fields: a[fields[i]]
    if n <= 4:
        (i, a), (j, b), (k, c), (l, d) = (pairs * 2)[:4]
        return lambda x: a[x[i]] & b[x[j]] & c[x[k]] & d[x[l]]
    if n <= 8:
        (i, a), (j, b), (k, c), (l, d) = pairs[:4]
        (p, e), (q, f), (r, g), (s, h) = pairs[-4:]
        return lambda x: (a[x[i]] & b[x[j]] & c[x[k]] & d[x[l]] &
                          e[x[p]] & f[x[q]] & g[x[r]] & h[x[s]])

    def match(fields):
        live = -1
        for col, row in pairs:
            live &= row[fields[col]]
            if not live:
                break
        return live
    return match


def competitor(payload):
    app, sizes, rules, batches = payload
    actions = [act for _, act in rules]
    index = _initial(sizes, rules)
    match = _matcher(index, len(actions))
    layers = {}
    out = []
    for pos, remove, insert, records in batches:
        if remove or insert:
            _replace(index, sizes, len(actions), pos, remove, insert)
            actions[pos:pos + remove] = [act for _, act in insert]
            match = _matcher(index, len(actions))
            layers.clear()

        if app == "route":
            for fields, default in records:
                live = match(fields)
                out.append(actions[-live.bit_length()] if live else default)
        elif app == "price":
            for fields, cents in records:
                live = match(fields)
                ledger = []
                while live:
                    n = live.bit_length()
                    code, rate, fee = actions[-n]
                    cents = (cents * (10000 + rate) + 5000) // 10000 + fee
                    if cents < 0:
                        cents = 0
                    ledger.append((code, cents))
                    live ^= 1 << (n - 1)
                out.append((cents, tuple(ledger)))
        elif app == "paint":
            for fields, width in records:
                live = match(fields)
                if not live:
                    out.append(())
                    continue
                key = live, width
                strokes = layers.get(key)
                if strokes is None:
                    result = []
                    while live:
                        n = live.bit_length()
                        ink, delta = actions[-n]
                        w = width + delta
                        result.append((ink, w if w > 1 else 1))
                        live ^= 1 << (n - 1)
                    strokes = layers[key] = tuple(result)
                out.append(strokes)
        else:
            raise ValueError("unknown application")
    return tuple(out)
