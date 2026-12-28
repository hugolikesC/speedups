"""Fold reflected samples, then reduce the remaining affine schedules."""

from math import gcd


def _tail(n, m, a, b):
    """Euclidean floor sum for a short or unmatched strip."""
    total = 0
    while n > 4:
        q, a = divmod(a, m)
        if a + a > m:
            # Take the nearer integer slope and reverse the residual strip.
            q += 1
            a = m - a
            b -= (n - 1) * a
        k, b = divmod(b, m)
        total += n * ((n - 1) * q + 2 * k) // 2
        n, b = divmod(n * a + b, m)
        m, a = a, m
    if n:
        total += b // m
        if n >= 2:
            total += (a + b) // m
            if n >= 3:
                total += (2 * a + b) // m
                if n == 4:
                    total += (3 * a + b) // m
    return total


def _line(n, m, a, b):
    """Cut at a nearby complete orbit before processing a residual strip."""
    if not a:
        return n * (b // m)
    if n <= 4:
        return _tail(n, m, a, b)
    g = gcd(a, m)
    period = m // g
    if n + n <= period:
        return _tail(n, m, a, b)
    whole = (n + period // 2) // period * period
    total = whole * ((whole - 1) * a + 2 * (b - b % g) - m + g) // (2 * m)
    if n < whole:
        return total - _tail(whole - n, m, a, b + n * a)
    if n > whole:
        return total + _tail(n - whole, m, a, b + whole * a)
    return total


def _ties(h, a, start, length):
    """Half-pixel ties on consecutive rows, counted from the top."""
    if (h ^ a) & 1:
        return 0
    g = gcd(h, a)
    period = h // g
    if period & 1 and (a // g) & 1:
        first = start + period // 2
        return (first + length) // period - first // period
    return 0


def _raster(window, records):
    lo, hi = window
    result = []
    for top, bottom, left, right, final_left, final_right in records:
        start = max(lo, top)
        stop = min(hi, bottom)
        n = stop - start
        if n <= 0:
            result.append(0)
            continue
        area = n * (right - left)
        dl, dr = final_left - left, final_right - right
        if dl != dr:
            h = bottom - top
            before, after = start - top, bottom - stop
            unmatched = abs(before - after)
            opposite = dl == -dr
            if unmatched < n:
                # The central strip reflects onto itself. Only one end remains.
                center = n - unmatched
                if opposite:
                    area += center * dr
                else:
                    margin = max(before, after)
                    area += (center * (dr - dl) + _ties(h, dl, margin, center)
                             - _ties(h, dr, margin, center)) // 2
                if before > after:
                    before += center
                n = unmatched
            if n:
                shift = 2 * before + 1
                right_sum = _line(n, h, dr, (shift * dr + h - 1) // 2)
                if opposite:
                    # Opposing displacements cancel except at half pixels.
                    area += 2 * right_sum + _ties(h, dr, before, n)
                else:
                    area += right_sum - _line(n, h, dl, (shift * dl + h - 1) // 2)
        result.append(area)
    return tuple(result)


def _storage(settings, records):
    block, size = settings
    result = []
    for count, change in records:
        first = size + change
        size += count * change
        paired = first + size
        if count <= 1 or not change:
            blocks = count * ((size + block - 1) // block)
            result.append((size, blocks, blocks * block - count * size))
            continue
        # If the endpoint sum is one beyond a block boundary, opposite
        # rounded counts have one fixed sum, independent of the slope.
        q, r = divmod(paired - 1, block)
        if not r:
            blocks = count * (q + 1) // 2
        else:
            blocks = _line(count, block, change, first + block - 1)
        result.append((size, blocks, blocks * block - count * paired // 2))
    return tuple(result)


def _pulse(n, m, a, b, width):
    """Count visits of (b+i*a) mod m to [0,width)."""
    if not n or not width:
        return 0
    if width == m:
        return n
    if width + width == m and (2 * b + (n - 1) * a + 1) % m == 0:
        return n // 2

    total = 0
    sign = 1
    if n > 2:
        g = gcd(a, m)
        period = m // g
        if n + n > period:
            turns, n = divmod(n, period)
            if n + n > period:
                # Missing visits run backwards from b-a. Reflect them to
                # keep the same step and the same half-open pulse.
                turns += 1
                n = period - n
                sign = -1
            total = turns * ((width - 1 - b % g) // g + 1)
            if sign < 0:
                b = width - 1 - b + a

    hits = 0
    while n > 2 and width:
        a %= m
        if a + a > m:
            # Reflect in the center of the accepted residues.
            a = m - a
            b = width - 1 - b
        b %= m
        if not a:
            if b < width:
                hits += n
            return total + sign * hits
        turns, end = divmod(b + n * a, m)
        if b < width:
            hits += (width - 1 - b) // a + 1
        if end < width:
            hits -= (width - 1 - end) // a + 1
        base, width = divmod(width, a)
        hits += turns * base
        # Visit the complete crossings in reverse order, starting at end.
        n, m, a, b = turns, a, m, end
    if n and width:
        hits += b % m < width
        if n == 2:
            hits += (b + a) % m < width
    return total + sign * hits


def _positive(n, m, a):
    """Floors at 1..n with no exact multiples of m in that index range."""
    total = 0
    while n > 4:
        q, a = divmod(a, m)
        total += n * (n + 1) // 2 * q
        if a + a > m:
            # Complementary floors at i sum to i-1. No lattice point ties.
            a = m - a
            height = n * a // m
            total += n * (n - 1 - 2 * height) // 2
            n, m, a = height, a, m
        else:
            height = n * a // m
            total += (n + 1) * height
            n, m, a = height, a, -m
    if n:
        total += a // m
        if n >= 2:
            total += 2 * a // m
            if n >= 3:
                total += 3 * a // m
                if n == 4:
                    total += 4 * a // m
    return total


def _dimmer(level, records):
    result = []
    for duration, target, n in records:
        a = target - level
        duty = n * level
        if n and a:
            if n == 1:
                level += a // duration
            elif n == duration:
                duty += ((n - 1) * a + gcd(n, a) - n) // 2
                level = target
            elif n <= 6:
                level += n * a // duration
                duty += a // duration
                if n >= 3:
                    duty += 2 * a // duration
                    if n >= 4:
                        duty += 3 * a // duration
                        if n >= 5:
                            duty += 4 * a // duration
                            if n == 6:
                                duty += 5 * a // duration
            elif duration - n <= 4:
                # Complete the ramp and remove the first hidden level plus
                # a few levels reached by stepping backwards from the goal.
                move = n * a // duration
                level += move
                duty += ((duration - 1) * a + gcd(duration, a) - duration) // 2 - move
                if n + 1 < duration:
                    duty -= a + (-a) // duration
                    if n + 2 < duration:
                        duty -= a + (-2 * a) // duration
                        if n + 3 < duration:
                            duty -= a + (-3 * a) // duration
            else:
                move, phase = divmod(n * a, duration)
                level += move
                if phase == duration - 1:
                    # Pair positions 1..n-1 about index n/2.
                    duty += (n - 1) * move // 2
                else:
                    g = gcd(duration, a)
                    period = duration // g
                    tail = n % period
                    if tail + tail > period:
                        tail -= period
                    full = n - tail
                    if full:
                        rise = full * a // duration
                        duty += ((full - 1) * rise + full // period - full) // 2
                        duty += tail * rise
                    if tail < 0:
                        duty += -tail + _positive(-tail, duration, a)
                    elif tail > 1:
                        duty += _positive(tail - 1, duration, a)
        result.append((level, duty))
    return tuple(result)


def improved(payload):
    kind, settings, records = payload
    if kind == "raster":
        return _raster(settings, records)
    if kind == "storage":
        return _storage(settings, records)
    if kind == "dimmer":
        return _dimmer(settings, records)
    if kind == "shutter":
        period, phase = settings
        result = []
        for n, step, opening, width in records:
            hits = _pulse(n, period, step, phase - opening, width)
            phase = (phase + n * step) % period
            result.append((hits, phase))
        return tuple(result)
    raise ValueError(kind)
