"""Exact totals for affine schedules, using only integer arithmetic."""

from math import gcd


def _floors(n, m, a, b):
    """Sum floor((a*i + b) / m) for 0 <= i < n and m > 0."""
    if not a or n < 2:
        return n * (b // m)
    if n * a % m == 0:
        # The orbit closes. The remainders are equally spaced by gcd(a, m).
        g = gcd(a, m)
        return n * ((n - 1) * a + 2 * (b - b % g) - m + g) // (2 * m)

    total = 0
    while n > 3:
        last = n - 1
        slope, r = divmod(a, m)
        if r + r > m:
            # Round the slope up, then read its negative remainder backwards.
            slope += 1
            r = m - r
            span = last * r
            b -= span
        else:
            span = last * r
        base, start = divmod(b, m)
        levels = (start + span) // m
        # Level j contributes n + floor((start - j*m) / r), 1 <= j <= levels.
        total += n * (last * slope + 2 * (base + levels)) // 2
        if not levels:
            return total
        n, m, a, b = levels, r, -m, start - m

    total += b // m
    if n >= 2:
        total += (a + b) // m
        if n == 3:
            total += (2 * a + b) // m
    return total


def _arc(n, m, step, offset, width):
    """Count a partial orbit, descending once for both pulse edges."""
    hits = 0
    while n and width:
        if n <= 2:
            hits += offset % m < width
            if n == 2:
                hits += (offset + step) % m < width
            return hits

        step %= m
        if step + step > m:
            step = m - step
            offset -= (n - 1) * step
        offset %= m
        if not step:
            return hits + (n if offset < width else 0)

        # Include the first partial pulse. Remove samples starting at the
        # exclusive endpoint that would be counted in the last full pulse.
        turns, end = divmod(offset + n * step, m)
        if offset < width:
            hits += 1 + (width - 1 - offset) // step
        if end < width:
            hits -= 1 + (width - 1 - end) // step

        # Each intervening pulse has q samples, plus one when its first
        # sample's offset (offset - j*m) % step is below the leftover width.
        q, width = divmod(width, step)
        hits += turns * q
        n, m, step, offset = turns, step, -m, offset - m
    return hits


def _pulse(n, m, step, offset, width):
    """Count residues in [0, width) and use at most half a residual orbit."""
    if not n or not width:
        return 0
    if width == m:
        return n
    if n <= 2:
        return _arc(n, m, step, offset, width)
    g = gcd(step, m)
    period = m // g
    if 2 * n <= period:
        return _arc(n, m, step, offset, width)

    # A full orbit visits each residue congruent to offset modulo g once.
    whole, tail = divmod(n, period)
    each = (width + g - 1 - offset % g) // g
    if tail + tail > period:
        # Walk the missing samples backwards from just before the start.
        missing = _arc(period - tail, m, -step, offset - step, width)
        return (whole + 1) * each - missing
    return whole * each + _arc(tail, m, step, offset, width)


def competitor(payload):
    kind, settings, records = payload
    out = []
    if kind == "raster":
        low, high = settings
        for top, bottom, left, right, left_end, right_end in records:
            start = max(low, top)
            count = min(high, bottom) - start
            if count <= 0:
                out.append(0)
                continue
            area = count * (right - left)
            dl, dr = left_end - left, right_end - right
            if dl != dr:
                height = bottom - top
                shift = 2 * (start - top) + 1
                # Fold the half-pixel bias into an integer intercept.
                area += _floors(count, height, dr, (shift * dr + height - 1) // 2)
                area -= _floors(count, height, dl, (shift * dl + height - 1) // 2)
            out.append(area)

    elif kind == "storage":
        block, size = settings
        for count, change in records:
            first = size + change
            size += count * change
            allocated = _floors(count, block, change, first + block - 1)
            logical = count * (first + size) // 2
            out.append((size, allocated, block * allocated - logical))

    elif kind == "shutter":
        period, phase = settings
        for count, step, opening, width in records:
            hits = _pulse(count, period, step, phase - opening, width)
            phase = (phase + count * step) % period
            out.append((hits, phase))

    elif kind == "dimmer":
        level = settings
        for duration, goal, shown in records:
            delta = goal - level
            duty = shown * level
            if shown and delta:
                move = shown * delta // duration
                if shown <= 5:
                    if shown >= 2:
                        duty += delta // duration
                    if shown >= 3:
                        duty += 2 * delta // duration
                    if shown >= 4:
                        duty += 3 * delta // duration
                    if shown == 5:
                        duty += 4 * delta // duration
                elif duration - shown <= 2:
                    # Complete the ramp using its exact remainder sum, then
                    # remove at most two undisplayed levels.
                    duty += ((duration - 1) * delta + gcd(duration, delta) - duration) // 2
                    if shown < duration:
                        duty -= move
                        if shown + 2 == duration:
                            duty -= (duration - 1) * delta // duration
                else:
                    duty += _floors(shown - 1, duration, delta, delta)
                level += move
            out.append((level, duty))
    else:
        raise ValueError(kind)
    return tuple(out)
