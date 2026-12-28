"""Share packed subexpressions between independent byte-column blocks."""


def _tariff(settings, ones):
    """Return weight, distance and service maps plus a possible flat price."""
    base, step, zone, fees = settings
    extra = bytes(fees)
    if extra.count(extra[0]) == len(extra):
        base += extra[0]
        extra = None
    else:
        extra = extra.ljust(256, b"\0")

    weight = distance = None
    if step < 256:  # step 1 is handled by the identity shortcut
        steps = ones // ((1 << (8 * step)) - 1)
        weight = (steps + base * ones).to_bytes(256, "big")
        base = 0
    if zone:
        # The big-endian bytes of index are 0, 1, ..., 255.
        index = (ones - 256) // 255
        bands = (index & (224 * ones)) >> 5
        distance = (bands * zone + base * ones).to_bytes(256, "big")
        base = 0
    if base and extra is not None:
        extra = (int.from_bytes(extra, "big") + base * ones).to_bytes(256, "big")
    return weight, distance, extra, base


def _blend(back, front, mask, cached):
    """Select a whole column, copy one run or combine a packed difference."""
    side = mask[0]
    different = 255 - side
    lo = mask.find(different)
    outside = front if side else back
    if lo < 0:
        return outside, cached
    hi = mask.rfind(different) + 1
    if mask.find(side, lo, hi) < 0:
        inside = back if side else front
        return b"".join((outside[:lo], inside[lo:hi], outside[hi:])), cached

    n = len(mask)
    read = int.from_bytes
    if cached is not None and back == cached[0] and front == cached[1]:
        old, change = cached[2], cached[3]
    elif n >= 512 and 2 * (hi - lo) <= n:
        old = read(back[lo:hi], "little")
        change = old ^ read(front[lo:hi], "little")
        selected = old ^ (change & read(mask[lo:hi], "little"))
        middle = selected.to_bytes(hi - lo, "little")
        return b"".join((outside[:lo], middle, outside[hi:])), cached
    else:
        old = read(back, "little")
        change = old ^ read(front, "little")
        cached = back, front, old, change
    return (old ^ (change & read(mask, "little"))).to_bytes(n, "little"), cached


def improved(payload):
    answers = []
    put = answers.append
    read = int.from_bytes
    zeros = {}
    left = right = None
    palette = tariff = cut = pairs = ones = None
    hosts = base_pair = None
    last = {}
    reuse = len(payload) > 1

    for kind, settings, columns in payload:
        n = len(columns[0])
        if kind == "switches":
            a, b = columns
            if a == b:
                try:
                    put(zeros[n])
                except KeyError:
                    zeros[n] = blank = bytes(n)
                    put(blank)
            else:
                if a == left:
                    if b == right:
                        put(delta)
                        continue
                elif a == right:
                    x = y
                else:
                    x = read(a, "little")
                y = read(b, "little")
                left, right = a, b
                delta = (x ^ y).to_bytes(n, "little")
                put(delta)
            continue

        if not n:
            put(b"")
            continue
        previous = last.get(kind) if reuse else None
        if previous:
            if settings != previous[0]:
                previous = None
            elif columns == previous[1]:
                put(previous[2])
                continue

        # Compile the last input to its exact contribution. Different raw
        # inputs can produce the same mask, price or room availability.
        if kind == "stencil":
            back, front, alpha = columns
            if settings == 0:
                put(front)
                continue
            if settings == 256 or back == front:
                put(back)
                continue
            if settings != cut:
                cut = settings
                rule = bytes(cut) + b"\xff" * (256 - cut)
            suffix = alpha.translate(rule)
        elif kind == "meeting":
            if pairs is None:
                if ones is None:
                    ones = read(b"\x01" * 256, "big")
                index = (ones - 256) // 255
                pairs = (index & (index >> 1) & (127 * ones)).to_bytes(256, "big")
            a, b, c, room = columns
            suffix = room.translate(pairs)
        elif kind == "rate":
            w, d, s = columns
            if settings[1] == 1:
                put(w)
                continue
            if settings != tariff:
                if n < 12:
                    base, step, zone, fees = settings
                    put(bytes([base + u // step + (v >> 5) * zone + fees[t]
                               for u, v, t in zip(w, d, s)]))
                    continue
                if ones is None:
                    ones = read(b"\x01" * 256, "big")
                wt, dt, fee, flat = _tariff(settings, ones)
                tariff = settings
                base_pair = None
            if wt is None and dt is None:
                put(s.translate(fee) if fee is not None else bytes((flat,)) * n)
                continue
            if fee is None and (wt is None or dt is None):
                put(w.translate(wt) if dt is None else d.translate(dt))
                continue
            suffix = s.translate(fee) if fee is not None else None
        else:
            raise ValueError(kind)

        if previous and suffix == previous[3] and columns[:-1] == previous[1][:-1]:
            result = previous[2]
        elif kind == "stencil":
            result, palette = _blend(back, front, suffix, palette)
        elif kind == "meeting":
            available = read(suffix, "little")
            if not available:
                result = bytes(n)
            else:
                if hosts is None or a != hosts[0] or b != hosts[1] or c != hosts[2]:
                    if a == b or a == c:
                        votes = read(a.translate(pairs), "little")
                    elif b == c:
                        votes = read(b.translate(pairs), "little")
                    else:
                        p = read(a.translate(pairs), "little")
                        q = read(b.translate(pairs), "little")
                        r = read(c.translate(pairs), "little")
                        votes = (p & q) | (r & (p | q))
                    hosts = a, b, c
                result = (available & votes).to_bytes(n, "little")

        else:  # rate
            if base_pair is None or w != base_pair[0] or d != base_pair[1]:
                subtotal = read(w.translate(wt), "little") if wt is not None else 0
                if dt is not None:
                    subtotal += read(d.translate(dt), "little")
                base_pair = w, d
            total = subtotal if suffix is None else subtotal + read(suffix, "little")
            result = total.to_bytes(n, "little")
        if reuse:
            last[kind] = settings, columns, result, suffix
        put(result)
    return tuple(answers)
