"""Emit balanced schedules by substituting two words with exact multiplicities."""


def _primitive(z, o, left, right):
    """Return phase-zero primitive, multiplicity and signed adjacent word size.

    With one byte per symbol, the last number is an inverse of the number
    of ones modulo primitive length. Multi-byte clients only need the first two.
    """
    if not o:
        return left, z, 0
    while True:
        q, z = divmod(z, o)
        right = left*q + right
        if not z:
            return right, o, len(left)
        q, o = divmod(o, z)
        left += right*q
        if not o:
            return left, z, -len(right)


def _path(points):
    unit = (b"\x00", b"\x01", b"\x02", b"\x03", b"\x04",
            b"\x05", b"\x06", b"\x07", b"\x08")
    x, y = x0, y0 = points[0]
    cross = 0
    pieces = []
    for u, v in points[1:]:
        cross += x*v - y*u
        dx, dy = u-x, v-y
        x, y = u, v
        sx = (dx > 0) - (dx < 0)
        sy = (dy > 0) - (dy < 0)
        diagonal = unit[4+sx+3*sy]
        n, m = abs(dx), abs(dy)
        if not n or not m or n == m:
            pieces.append(diagonal*max(n, m))
            continue
        if n > m:
            axis, turn = unit[4+sx], sx*sy
        else:
            n, m = m, n
            axis, turn = unit[4+3*sy], -sx*sy
        # Single minority moves and exact alternation need no word reduction.
        if m == 1 or m == n-1:
            mid = n//2
            if m == 1:
                pieces.append(axis*((n-1)//2) + diagonal + axis*mid)
            else:
                pieces.append(diagonal*mid + axis + diagonal*((n-1)//2))
            if n % 2 == 0:
                cross -= turn
            continue
        if 2*m == n:
            pieces.append((diagonal+axis)*m)
            cross -= turn*m
            continue
        word, copies, inverse = _primitive(n-m, m, axis, diagonal)
        p = len(word)
        # Half-up rounding shifts the reduced phase by floor(p/2).
        if p & 1:
            start = (inverse*(p//2)) % p
        else:
            start = p//2
            cross -= turn*copies
        pieces.append((word[start:] + word[:start])*copies)
    return b"".join(pieces), cross + x*y0 - y*x0


def _leb(value):
    if value < 128:
        return bytes((value,))
    out = bytearray()
    while value >= 128:
        out.append((value & 127) + 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def _files(records):
    answers = []
    for rows, groups in records:
        size, rem = divmod(rows, groups)
        low = _leb(size)
        if rem:
            word, copies, _ = _primitive(groups-rem, rem, low, _leb(size+1))
        else:
            word, copies = low, groups
        # Subtract the mean remainder times the number of groups.
        ends = (rows*(groups+1) - groups + copies)//2
        answers.append((word*copies, ends))
    return tuple(answers)


def _section(length, z, o, phase, count, high):
    """Return an arbitrary finite window without expanding a remote period."""
    low = b"\0"
    skip = 0
    # Index of carry j, starting at j=0, is j + (z*j + b)//o.
    b = z+o-1-phase
    moment = count*(count-1)//2
    while o:
        q, r = divmod(z, o)
        if q*len(low) + len(high) >= length:
            # The remaining positions are a reflected subset of original
            # carries, spaced by at least q*len(low)+len(high) bytes.
            assert count <= 1
            if count:
                moment += b//o
            break
        whole, b = divmod(b, o)
        moment += count*(2*whole + (count-1)*q)//2
        count, b = divmod(count*r+b, o)

        # Absorb q low tokens into the following high. Move the start back
        # to that word's boundary, remembering the bytes to discard.
        if phase >= r+o:
            prior, phase = divmod(phase-r, o)
            skip += prior*len(low)
            phase += r
        low, high = low*q+high, low
        z, o = o, r
        phase = z+o-1-phase  # swap the letters by complementing the phase

    if not o:
        copies = (length+skip+len(low)-1)//len(low)
        return (low*copies)[skip:skip+length], moment

    pieces = []
    while length:
        if phase < z:
            word = low
            run = (z+o-1-phase)//o
            phase += run*o
        else:
            word = high
            run, phase = divmod(phase, z)
        needed = (length+skip+len(word)-1)//len(word)
        piece = (word*min(run, needed))[skip:skip+length]
        pieces.append(piece)
        length -= len(piece)
        skip = 0
    return b"".join(pieces), moment


def _route(job):
    n, base, step, phase, lanes, lane, first = job
    hits, stop = divmod(phase+n*step, base)
    cursor = first+n, stop, (lane+n) % lanes
    if not hits:
        return b"\0"*n, cursor, 0, 0
    if lanes > 1:
        cycle = bytes(range(lane+1, lanes+1)) + bytes(range(1, lane+1))
        tags = (cycle*((n+lanes-1)//lanes))[:n]
    if hits == n:
        mask = tags if lanes > 1 else b"\1"*n
        moment = n*(n-1)//2
    else:
        high = b"\xff" if lanes > 1 else b"\1"
        mask, moment = _section(n, base-step, step, phase, hits, high)
        if lanes > 1:
            selected = int.from_bytes(mask, "little") & int.from_bytes(tags, "little")
            mask = selected.to_bytes(n, "little")
    return mask, cursor, hits, first*hits+moment


def competitor(payload):
    task, data = payload
    if task == "outline":
        return _path(data)
    if task == "index":
        return _files(data)
    if task == "frames":
        return _route(data)
    raise ValueError(task)
