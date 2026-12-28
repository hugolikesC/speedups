"""Balanced byte schedules from endpoint phases and repeated words."""

from math import gcd


def _period(z, o, low, high):
    """Positive multiplicities. The signed neighbor size is in bytes."""
    if z < o:
        q, o = divmod(o, z)
        low += high * q
        if not o:
            return low, z, -len(high)
    while True:
        if o == 1:
            return low * z + high, 1, len(low)
        q, z = divmod(z, o)
        high = low * q + high
        if not z:
            return high, o, len(low)
        if z == 1:
            return low + high * o, 1, -len(high)
        q, o = divmod(o, z)
        low += high * q
        if not o:
            return low, z, -len(high)


def _outline(points):
    x, y = x0, y0 = points[0]
    area = 0
    parts = []
    for u, v in points[1:]:
        area += x*v - y*u
        n, m = u-x, v-y
        x, y = u, v

        # Horizontal, vertical, diagonal and orientation in each quadrant.
        if n < 0:
            n = -n
            if m < 0:
                m = -m
                h, vstep, d, turn = b"\x03", b"\x01", b"\x00", 1
            else:
                h, vstep, d, turn = b"\x03", b"\x07", b"\x06", -1
        elif m < 0:
            m = -m
            h, vstep, d, turn = b"\x05", b"\x01", b"\x02", -1
        else:
            h, vstep, d, turn = b"\x05", b"\x07", b"\x08", 1
        if n < m:
            n, m, h, turn = m, n, vstep, -turn
        if not m:
            parts.append(h * n)
            continue
        z = n - m
        if not z:
            parts.append(d * n)
            continue

        # Half ties go to the diagonal. Two minority steps are at the
        # quarter points, with the opposite rounding for axial steps.
        if m == z:
            parts.append((d + h) * m)
            area -= turn*m
        elif m == 1 or z == 1:
            a, b = (n-1)//2, n//2
            parts.append(h*a + d + h*b if m == 1 else d*b + h + d*a)
            if not n & 1:
                area -= turn
        elif m == 2 or z == 2:
            a, b = (n-1)//4, n//4
            mid = n-2-a-b
            parts.append(h*a + d + h*mid + d + h*b if m == 2
                         else d*b + h + d*mid + h + d*a)
            if not n & 3:
                area -= 2*turn
        else:
            word, copies, neighbor = _period(z, m, h, d)
            p = len(word)
            if p & 1:
                # A negative cut is a suffix offset. No modular product.
                cut = (p-neighbor)//2 if neighbor & 1 else -neighbor//2
            else:
                cut = p//2
                area -= turn*copies
            parts.append((word[cut:] + word[:cut]) * copies)
    return b"".join(parts), area + x*y0 - y*x0


def _unsigned(x):
    if x < 128:
        return bytes((x,))
    if x < 16384:
        return bytes((128 | (x & 127), x >> 7))
    out = bytearray()
    while x >= 128:
        out.append(128 | (x & 127))
        x >>= 7
    out.append(x)
    return bytes(out)


def _neighbors(x):
    """Encode x and x+1 with one shared upper part in base 128."""
    if x < 127:
        return bytes((x,)), bytes((x+1,))
    digit = x & 127
    if digit != 127:
        top = _unsigned(x >> 7)
        return bytes((128+digit,)) + top, bytes((129+digit,)) + top
    # Carry through a run of full digits. A change of width also moves
    # the terminator of the old encoding.
    y = x + 1
    run = ((y & -y).bit_length()-1)//7
    upper = x >> (7*run)
    if not upper:
        return b"\xff"*(run-1) + b"\x7f", b"\x80"*run + b"\x01"
    before, after = _neighbors(upper)
    return b"\xff"*run + before, b"\x80"*run + after


def _index(files):
    results = []
    for rows, groups in files:
        size, extra = divmod(rows, groups)
        if extra:
            low, high = _neighbors(size)
            word, repeats, _ = _period(groups-extra, extra, low, high)
        else:
            word, repeats = _unsigned(size), groups
        ends = (rows*(groups+1) - groups + repeats)//2
        results.append((word * repeats, ends))
    return tuple(results)


def _window(n, base, step, h, e, k, high):
    """Return enough mask bytes for repetition and the full position sum."""
    low = b"\x00"
    size = n
    skip = total = 0
    sign = 1
    while 1 < k < n:
        # Extend the left end to the preceding carry and strip the right
        # end back to the last carry. The middle has exactly k whole gaps.
        q, r = divmod(base, step)
        left, h = divmod(h, step)
        right, e = divmod(e, step)
        skip += left * len(low)
        total += sign * k * (2*(n-right-1) - q*(k-1))
        short = low * (q-1) + high
        if not r:
            # All gaps are identical. Restoring the endpoints just rotates
            # this period. This also supplies the discarded trailing runs.
            return short[skip:] + short[:skip], total//2

        n, k = k, n + left - right - q*k
        low, high = short, low + short
        base, step = step, r
        h, e = base-1-h, base-1-e
        sign = -sign

    # The original right endpoint lies at or inside the very next word.
    # The exit phase selects it, so no stack of trailing pieces is needed.
    following = high if e + step >= base else low
    if k == 1:
        right = e//step
        pos = n-right-1
        main = low * pos + high + low * right
        total += sign * 2*pos
    else:
        token = high if k else low
        if k:
            total += sign * n*(n-1)
        if token is following or skip + size == n*len(token):
            return token[skip:] + token[:skip], total//2
        main = token * n
    need = skip + size - len(main)
    return main[skip:] + following[:need], total//2


def _fill(word, size):
    whole, tail = divmod(size, len(word))
    return word * whole + word[:tail]


def _frames(job):
    n, base, step, phase, lanes, lane, first = job
    k, end = divmod(phase+n*step, base)
    cursor = first+n, end, (lane+n) % lanes
    if not k:
        return b"\x00"*n, cursor, 0, 0
    if k == 1:
        right = end//step
        pos = n-right-1
        tag = bytes(((lane+pos) % lanes + 1,))
        return b"\x00"*pos + tag + b"\x00"*right, cursor, 1, first+pos
    if k == n:
        word = b"\x01"
        moment = n*(n-1)//2
    else:
        word, moment = _window(n, base, step, phase, end, k,
                               b"\x01" if lanes == 1 else b"\xff")
    if lanes > 1:
        # Color at most one joint period, even on a very long recording.
        cycle = bytes(range(lane+1, lanes+1)) + bytes(range(1, lane+1))
        if k == n:
            word = cycle
        else:
            width = len(word)
            if width < n:
                width = min(n, width * (lanes//gcd(lanes, width)))
                if width != len(word):
                    word = _fill(word, width)
            tags = _fill(cycle, width)
            marked = int.from_bytes(word, "little") & int.from_bytes(tags, "little")
            word = marked.to_bytes(width, "little")
    if len(word) != n:
        word = _fill(word, n)
    return word, cursor, k, first*k + moment


def improved(payload):
    op, data = payload
    if op == "outline":
        return _outline(data)
    if op == "index":
        return _index(data)
    if op == "frames":
        return _frames(data)
    raise ValueError(op)
