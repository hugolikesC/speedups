"""Exact offline snapshots with a bounded pass in request order."""

from bisect import bisect_right
from itertools import chain


# Only the first pass is speculative. The fallback visits disjoint gaps.
_LIMIT = 64


def _smooth(initial, pixels, requests, ordered=False):
    answers = []
    x, pos = initial, 0
    for group in requests:
        samples = bytearray()
        for end in group:
            if end == pos + 1:
                x = (x + pixels[pos]) >> 1
            elif end != pos:
                if end < pos:
                    pos, x = 0, initial
                if end - pos < 9:
                    for p in pixels[pos:end]:
                        x = (x + p) >> 1
                else:
                    # Nine halvings leave a single unresolved carry.
                    j = end - 9
                    a, b, c, d, e, f, g, h, i = pixels[j:end]
                    s = (a + (b << 1) + (c << 2) + (d << 3) + (e << 4)
                         + (f << 5) + (g << 6) + (h << 7) + (i << 8))
                    need = 512 - (s & 511)
                    limit = pos if ordered else max(pos, end - _LIMIT)
                    while 0 < need <= 255 and j > limit:
                        j -= 1
                        need = 2 * need - pixels[j]
                    if j > pos and 0 < need <= 255:
                        return None
                    x = (s >> 9) + (x >= need)
            samples.append(x)
            pos = end
        answers.append(bytes(samples))
    return tuple(answers)


def _viewport(initial, height, rows, requests, ordered=False):
    answers = []
    span = height - 1
    last_top = 256 - height
    pos, x = 0, initial
    for group in requests:
        reply = []
        for end in group:
            if end < pos:
                pos, x = 0, initial
            if end > pos:
                last = rows[end - 1]
                if end == pos + 1:
                    if last < x:
                        x = last
                    elif last > x + span:
                        x = last - span
                elif last == 0 or last == 255 or not span:
                    x = last if last < last_top else last_top
                else:
                    # Surviving top interval is [large - span, small].
                    large = last if last > span else span
                    small = last if last < last_top else last_top
                    cursor = end - 1
                    while True:
                        start = max(pos, cursor - (_LIMIT - 1))
                        for row in reversed(rows[start:cursor]):
                            if row < small:
                                if row <= large - span:
                                    x = large - span
                                    break
                                small = row
                            elif row > large:
                                if row >= small + span:
                                    x = small
                                    break
                                large = row
                        else:
                            if start > pos:
                                if not ordered:
                                    return None
                                cursor = start
                                continue
                            if x > small:
                                x = small
                            elif x < large - span:
                                x = large - span
                        break
                pos = end
            reply.append((x, x + height))
        answers.append(tuple(reply))
    return tuple(answers)


def _stock(initial, capacity, streams, requests, ordered=False, origin=0):
    supply, sales = streams
    x, pos = initial, origin
    answers = []
    for group in requests:
        reply = []
        for end in group:
            if end < pos:
                pos, x = 0, initial
            if end == pos + 1:
                x += supply[pos]
                if x > capacity:
                    x = capacity
                x -= sales[pos]
                if x < 0:
                    x = 0
            elif end > pos:
                # Suffix map is clamp(input + delta, low, capacity + high).
                low = high = delta = 0
                start = pos if ordered else max(pos, end - _LIMIT)
                for j in range(end - 1, start - 1, -1):
                    delta -= sales[j]
                    if delta < high:
                        high = delta
                        if low - high >= capacity:
                            x = low
                            break
                    delta += supply[j]
                    if delta > low:
                        low = delta
                        if low - high >= capacity:
                            x = capacity + high
                            break
                else:
                    if start > pos:
                        return None
                    x += delta
                    if x < low:
                        x = low
                    elif x > capacity + high:
                        x = capacity + high
            reply.append(x)
            pos = end
        answers.append(tuple(reply))
    return tuple(answers)


def _pack(x, capacity, streams, points, values):
    """Advance across similar flows in a virtual coordinate system.

    Keep a prefix even when the actual state clips. Stop before any gap
    whose extrema fail to certify its final offset.
    """
    supply, sales = streams
    start, end = 0, points[-1]
    if end < 256:
        return start, x
    index = 1 if points[0] == 0 else 0
    guard = 31
    ceiling = 255 - guard
    bias = ceiling // 2
    wide = bytes(guard + 1) + b"\1" * (255 - guard)
    unsafe = bytes(ceiling + 1) + b"\1" * guard
    while end - start >= 256:
        n = min(16384, end - start)
        a = supply[start:start + n]
        b = sales[start:start + n]
        cap = capacity
        if 1 in a.translate(wide) or 1 in b.translate(wide):
            # Subtract the same amount from both operations and capacity.
            # Even the first event is exact if x exceeds the reduced cap.
            common = min(min(a), min(b))
            if not common or common >= cap or max(max(a), max(b)) > common + guard:
                break
            reduce_by = bytes(common) + bytes(range(256 - common))
            a, b = a.translate(reduce_by), b.translate(reduce_by)
            cap -= common
        sold = int.from_bytes(b, "little")
        delta = int.from_bytes(a, "little") - sold + bias
        # Divide only an n-byte integer. The remainder supplies a repeated
        # digit instead of constructing a double-width numerator.
        q, r = divmod(delta, 255)
        packed = int.from_bytes(bytes([r]) * n, "little") - q
        if packed < 0:
            packed += 1 << (8 * n)
        post = packed.to_bytes(n, "little")

        # Inside this smaller band no actual clipping is possible either.
        offset = x - bias
        lo = max(0, -offset)
        hi = min(ceiling, cap - offset - guard)
        if lo <= hi:
            bad = b"\1" * lo + bytes(hi + 1 - lo) + b"\1" * (255 - hi)
            clean = post.translate(bad).find(1)
            if clean < 0:
                clean = n
        else:
            clean = 0
        if clean == n:
            valid = n
        else:
            valid = post.translate(unsafe).find(1, clean)
            if valid < 0:
                valid = n

        # Only whole, verified gaps reach the answer table. The block end
        # also acts as a temporary checkpoint, whether requested or not.
        while index < len(points) and points[index] <= start + clean:
            t = points[index]
            values[t] = post[t - start - 1] + offset
            index += 1
        done = clean
        if valid > clean:
            filled = (packed + sold).to_bytes(n + 1, "little")
            while done < valid:
                # The final request is at least as far as the block end.
                t = points[index]
                j = min(t - start, valid)
                lower = -min(post[done:j])
                upper = cap - max(filled[done:j])
                if lower > upper:
                    return start + done, post[done - 1] + offset if done else x
                if offset < lower:
                    offset = lower
                elif offset > upper:
                    offset = upper
                if start + j == t:
                    values[t] = post[j - 1] + offset
                    index += 1
                done = j
        if not done:
            break
        x = post[done - 1] + offset
        start += done
        if done < n // 2:
            break
    return start, x


def improved(payload):
    kind, initial, size, data, requests = payload
    if kind == "smooth":
        answers = _smooth(initial, data, requests)
    elif kind == "viewport":
        if size == 256:
            return tuple(((0, 256),) * len(group) for group in requests)
        answers = _viewport(initial, size, data, requests)
    else:
        if size == 0:
            return tuple((0,) * len(group) for group in requests)
        answers = _stock(initial, size, data, requests)
    if answers is not None:
        return answers

    # At least one dependency was long. Collapse duplicates and bound all
    # further scalar history visits by sweeping disjoint sorted gaps.
    points = sorted(set(chain.from_iterable(requests)))
    if kind == "smooth":
        samples, = _smooth(initial, data, (points,), True)
        get = dict(zip(points, samples)).__getitem__
        return tuple(bytes(map(get, group)) for group in requests)
    if kind == "viewport":
        ranges, = _viewport(initial, size, data, (points,), True)
        values = dict(zip(points, ranges))
    else:
        values = {0: initial}
        pos, x = _pack(initial, size, data, points, values)
        rest = points[bisect_right(points, pos):]
        if rest:
            levels, = _stock(x, size, data, (rest,), True, pos)
            values.update(zip(rest, levels))
    get = values.__getitem__
    return tuple(tuple(map(get, group)) for group in requests)
