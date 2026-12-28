"""Cold byte-column kernels. Each call owns its temporary tables and zero banks."""


def _stairs(width, rise, start):
    """Byte j is start + rise * (j // width), assumed to fit in a byte."""
    count = 255 // width
    if not count:
        return bytes((start,)) * 256
    # The first differences have a nonzero byte only at each step boundary.
    events = bytes((start,)) + (bytes(width - 1) + bytes((rise,))) * count
    # (256**256 - 256**k) // 255 has ones in lanes k through 255.
    high = (start + rise * count) << (8 * 256)
    return ((high - int.from_bytes(events, "little")) // 255).to_bytes(256, "little")


def _tariff(settings):
    """Fold constants into the first active column, then add any other terms."""
    base, step, zone, fees = settings
    extra = bytes(fees)
    if extra.count(extra[0]) == len(extra):
        base += extra[0]
        extra = None
    else:
        extra = extra.ljust(256, b"\0")
    if step <= 255:
        distance = _stairs(32, zone, 0) if zone else None
        return 0, _stairs(step, 1, base), distance, extra
    if zone:
        return 1, _stairs(32, zone, base), None, extra
    if extra is None:
        return None, bytes((base,)), None, None
    if base:
        # With only service varying, add the flat charge once per valid ID.
        offset = int.from_bytes(bytes((base,)) * len(fees), "little")
        extra = (int.from_bytes(extra, "little") + offset).to_bytes(256, "little")
    return 2, extra, None, None


def _quotes(columns, tables):
    index, rule, zone, fee = tables
    if index is None:
        return rule * len(columns[0])
    if zone is None and fee is None:
        return columns[index].translate(rule)
    read = int.from_bytes
    total = read(columns[index].translate(rule), "little")
    if zone is not None:
        total += read(columns[1].translate(zone), "little")
    if fee is not None:
        total += read(columns[2].translate(fee), "little")
    return total.to_bytes(len(columns[0]), "little")


def _stencil(back, front, mask):
    # Treat the first pixel's side as the base. One interval needs only slices.
    side = mask[0]
    other = 255 - side
    start = mask.find(other)
    if start < 0:
        return front if side else back
    stop = mask.find(side, start)
    if stop < 0 or mask.find(other, stop) < 0:
        base, fill = (front, back) if side else (back, front)
        if stop < 0:
            return base[:start] + fill[start:]
        return b"".join((base[:start], fill[start:stop], base[stop:]))

    read = int.from_bytes
    old = read(back, "little")
    difference = old ^ read(front, "little")
    changed = difference & read(mask, "little")
    if not changed:
        return back
    if changed == difference:
        return front
    return (old ^ changed).to_bytes(len(mask), "little")


def _meet(columns, starts):
    a, b, c, room = columns
    n = len(room)
    read = int.from_bytes
    free = read(room, "little")
    # Only bit 7 can see the next byte. Clear it once in the mandatory room.
    free &= (free >> 1) & starts
    if not free:
        return bytes(n)
    if a == b or a == c:
        common = a
    elif b == c:
        common = b
    else:
        common = None
    if common is not None:
        pair = read(common, "little")
        return (free & pair & (pair >> 1)).to_bytes(n, "little")
    x, y, z = read(a, "little"), read(b, "little"), read(c, "little")
    x &= x >> 1
    y &= y >> 1
    z &= z >> 1
    # Flip x's vote precisely where both other pair votes disagree with x.
    majority = x ^ ((x ^ y) & (x ^ z))
    return (free & majority).to_bytes(n, "little")


def competitor(payload):
    """Return one immutable byte column per block, in the original order."""
    answers = []
    blanks = {}
    previous_rate = previous_cut = None
    previous_size = -1
    read = int.from_bytes
    for kind, settings, columns in payload:
        n = len(columns[0])
        if kind == "switches":
            old, new = columns
            if old == new:
                result = blanks.get(n)
                if result is None:
                    blanks[n] = result = bytes(n)
            else:
                result = (read(old, "little") ^ read(new, "little")).to_bytes(n, "little")
        elif kind == "meeting":
            if n != previous_size:
                starts = read(b"\x7f" * n, "little")
                previous_size = n
            result = _meet(columns, starts)
        elif kind == "stencil":
            back, front, alpha = columns
            if settings == 0:
                result = front
            elif settings == 256 or back == front:
                result = back
            elif n < 8:
                result = bytes([y if z >= settings else x for x, y, z in zip(*columns)])
            else:
                if settings != previous_cut:
                    rule = bytes(settings) + b"\xff" * (256 - settings)
                    previous_cut = settings
                result = _stencil(back, front, alpha.translate(rule))
        elif kind == "rate":
            base, step, zone, fees = settings
            if step == 1:  # The full-domain rate bound forces all other terms to zero.
                result = columns[0]
            elif n < 16:
                result = bytes([base + w // step + d // 32 * zone + fees[s]
                                for w, d, s in zip(*columns)])
            else:
                if settings != previous_rate:
                    tables = _tariff(settings)
                    previous_rate = settings
                result = _quotes(columns, tables)
        else:
            raise ValueError(kind)
        answers.append(result)
    return tuple(answers)
