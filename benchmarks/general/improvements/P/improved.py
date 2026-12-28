"""Online integer reports with sparse expiry buckets and packed affine bands."""

from bisect import bisect_left, bisect_right
from math import gcd
from struct import Struct


def _line_rank(row, x):
    chars, margin, width = row
    cols = (x - margin) // width
    return -((chars - 1) // cols) if cols > 1 else 1 - chars


def _line(row, rank, sign):
    chars, margin, width = row
    n = chars - 1
    q = -rank
    if sign > 0:
        expiry = margin + (n // q + 1) * width if q else None
    else:
        expiry = 1 - margin - (n // (q + 1) + 1) * width if q < n else None
    return q + 1, expiry


def _departure_rank(route, x):
    # This lower bound skips every tie at x, without inspecting platforms.
    return bisect_left(route, (x + 1,))


def _departure(route, rank, sign):
    result = route[rank] if rank < len(route) else None
    if sign > 0:
        expiry = result[0] if result is not None else None
    else:
        expiry = 1 - route[rank - 1][0] if rank else None
    return result, expiry


def _quotient_rank(row, x):
    a, b, d, cap = row
    q = (a * x + b) // d
    return 0 if q < 0 else cap if cap is not None and q > cap else q


def _quotient(row, rank, sign):
    a, b, d, cap = row
    if sign > 0:
        expiry = ((rank + 1) * d - b + a - 1) // a if rank != cap else None
    else:
        expiry = -((rank * d - b - 1) // a) if rank else None
    return rank, expiry


def _sweep(rows, locate, project, origin, sign, root):
    """Advance in z = sign*x. Each expiry is the first tick past a rank."""
    cursor = sign * origin
    pending = {}
    values = []
    ranks = list(root)
    for i, row in enumerate(rows):
        value, t = project(row, ranks[i], sign)
        values.append(value)
        if t is not None:
            pending.setdefault(t, []).append(i)

    starts = [cursor]
    pages = [tuple(values)]
    holes = {}

    def read(x):
        nonlocal cursor
        z = x * sign
        if z < cursor:
            j = bisect_right(starts, z) - 1
            page = pages[j]
            hole = holes.get(j)
            if hole is None:
                return page
            # Most events jump just one rank. Reuse the destination value
            # after its arrival, even if a different row left a gap.
            early, skipped = hole
            patch = None
            for t, indices in early:
                if t <= z:
                    if patch is None:
                        patch = list(page)
                    for i in indices:
                        if skipped and z < skipped.get(i, t):
                            row = rows[i]
                            patch[i] = project(row, locate(row, x), sign)[0]
                        else:
                            patch[i] = pages[j + 1][i]
            return page if patch is None else tuple(patch)

        if not pending:
            return pages[-1]
        last, cursor = cursor, z
        if z == last + 1:
            group = pending.pop(z, None)
            if group is None:
                return pages[-1]
            crossed = [(z, group)]
        elif z - last <= len(pending):
            crossed = [(t, pending.pop(t)) for t in range(last + 1, z + 1)
                       if t in pending]
        else:
            # Never walk the full distance of a very large jump.
            due = [t for t in pending if t <= z]
            crossed = [(t, pending.pop(t)) for t in due]
        if not crossed:
            return pages[-1]

        begin = first = crossed[0][0]
        skipped = None
        for t, indices in crossed:
            if t > begin:
                begin = t
            if t < first:
                first = t
            for i in indices:
                row = rows[i]
                # Crossing the old boundary forces at least one rank change.
                # The next expiry certifies whether exactly one suffices.
                rank = ranks[i] + sign
                value, expiry = project(row, rank, sign)
                if expiry is not None and expiry <= z:
                    rank = locate(row, x)
                    value, expiry = project(row, rank, sign)
                    if t < z:
                        # The opposite expiry always exists after a change.
                        entry = 1 - project(row, rank, -sign)[1]
                        if skipped is None:
                            skipped = {}
                        skipped[i] = entry
                        if entry > begin:
                            begin = entry
                ranks[i] = rank
                values[i] = value
                if expiry is not None:
                    pending.setdefault(expiry, []).append(i)

        if first < begin:
            early = [(t, indices) for t, indices in crossed if t < begin]
            holes[len(pages) - 1] = early, skipped
        starts.append(begin)
        pages.append(tuple(values))
        return pages[-1]

    return pages[0], read


def _sparse(rows, queries, locate, project):
    it = iter(queries)
    origin = next(it)
    root = tuple(locate(row, origin) for row in rows)
    page, right = _sweep(rows, locate, project, origin, 1, root)
    left = None
    cache = {origin: page}
    replies = [page]
    for x in it:
        page = cache.get(x)
        if page is None:
            if x > origin:
                page = right(x)
            else:
                if left is None:
                    _, left = _sweep(rows, locate, project, origin, -1, root)
                page = left(x)
            cache[x] = page
        replies.append(page)
    return tuple(replies)


def _band(data, origin, length, pack, unpack):
    """Compile one certified interval into independent fixed-point lanes."""
    slopes, bases = [], []
    low = high = False
    for a, b, d, cap in data:
        p = a * origin + b
        end = p + a * (length - 1)
        if cap == 0 or end < d:
            base = slope = 0
        elif cap is not None and p >= cap * d:
            base, slope = cap << 32, 0
        else:
            # Rounding both terms upward contributes less than t+1 units
            # of error. length*d <= 2**32 keeps the integer part exact.
            base = ((p << 32) + d - 1) // d
            slope = ((a << 32) + d - 1) // d
            if cap is not None and end >= cap * d:
                high = True
        if base < -(1 << 63) or base + slope * (length - 1) >= 1 << 63:
            return None
        if base < 0:
            low = True
        slopes.append(slope)
        bases.append(base)

    def join(words):
        return int.from_bytes(pack(*words), 'little')

    stride = join(slopes)
    if low or high:
        guards = int.from_bytes(b'\x00\x00\x00\x00\x00\x00\x00\x80' * len(data), 'little')
    if low:
        initial = join([base + (1 << 63) for base in bases])
    else:
        initial = join(bases)
    if high:
        # A cap above the largest representable integer cannot bind.
        # All rows of a job have caps or all are unbounded.
        ceiling = join([min(row[3], 0x7fffffff) << 32 for row in data])
        offset = guards - ceiling
    byte_count = 8 * len(data)

    def evaluate(t):
        v = initial + stride * t
        if low:
            # Expand each nonnegative lane's top bit to 63 low bits.
            g = v & guards
            v &= g - (g >> 63)
        if high:
            g = (v + offset) & guards
            v ^= (v ^ ceiling) & (g - (g >> 63))
        return unpack(v.to_bytes(byte_count, 'little'))

    return evaluate


def _dense(data, queries):
    n = len(data)
    length = min(1024, (1 << 32) // max(row[2] for row in data))
    if n >= 8 and length >= 8:
        pack = Struct(f'<{n}Q').pack
        unpack = Struct('<' + '4xI' * n).unpack
    else:
        length = 0
    cache, replies = {}, []
    band = None
    refresh = 0
    for x in queries:
        page = cache.get(x)
        if page is None:
            if band is not None and 0 <= x - origin < length:
                page = band(x - origin)
            elif length and len(cache) >= refresh:
                origin = x - length // 2
                band = _band(data, origin, length, pack, unpack)
                refresh = len(cache) + 8
                if band is None:
                    length = 0
                else:
                    page = band(x - origin)
            if page is None:
                values = []
                for a, b, d, cap in data:
                    q = (a * x + b) // d
                    values.append(0 if q < 0 else cap if cap is not None and q > cap else q)
                page = tuple(values)
            cache[x] = page
        replies.append(page)
    return tuple(replies)


def _affine(kind, rows):
    data = []
    slow = 0
    for row in rows:
        if kind == 'ship':
            units, waste, stock, carton, pallet = row
            a, d = units * (1000 + waste), 1000 * carton * pallet
            b, cap = d - 1 - 1000 * stock, None
        else:
            start, trim, hz, num, den, size = row
            a, d = hz * num, 1000 * den
            b, cap = trim * d - start * a, size - 1
        if d > 1 << 22:
            # Reducing a long denominator may make a full band possible.
            # Floor division of b here is exact even for a negative offset.
            g = gcd(a, d)
            a, b, d = a // g, b // g, d // g
        data.append((a, b, d, cap))
        if 4 * a < d:
            slow += 1
    return data, slow


def improved(payload):
    """Return immutable row vectors for each successive requested position."""
    kind, rows, queries = payload
    if kind not in ('wrap', 'next', 'ship', 'audio'):
        raise ValueError(kind)
    if not queries or not rows:
        return tuple(() for _ in queries)
    if kind == 'wrap':
        return _sparse(rows, queries, _line_rank, _line)
    if kind == 'next':
        return _sparse(rows, queries, _departure_rank, _departure)

    data, slow = _affine(kind, rows)
    if 2 * slow > len(data):
        return _sparse(data, queries, _quotient_rank, _quotient)
    return _dense(data, queries)
