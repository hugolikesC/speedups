"""Count registration samples by summing concentric bands of both marks.

For radius r the weight is one full band |y| <= r plus gain copies of
each band |y| <= k for k = 0,...,r-1. Both marks share the same bands.
Only their 33 possible widths matter, regardless of the scan length.
"""

# Base 2**32 digits in increasing order are all ones, or 0,1,...,32.
_ONES = ((1 << (33*32)) - 1) // ((1 << 32) - 1)
_RAMP = ((32 << (33*32)) - _ONES + 1) // ((1 << 32) - 1)
_SIX = 63 * _ONES
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _partial(n, a, b, d, mark, gain, total):
    """Handle a scan stopped early, splitting abs(y) at the first negative y."""
    peak = mark[6][1]
    r = peak // gain
    start = (b - (r + 1)*d) // (-a) + 1
    if n <= start:
        return 0
    stop = min(n, (b + r*d) // (-a) + 1)
    middle = min(stop, b // (-a) + 1)
    absolute = (2*total(middle, a, b, d, _Y) - total(start, a, b, d, _Y)
                - total(stop, a, b, d, _Y))
    return peak * (stop - start) - gain * absolute


def solve(n, a, b, d, expr, total):
    _, strip, (_, left, right) = expr
    opening = strip[6]
    if n < 2:
        return n * opening
    warm = -strip[5]
    samples = n * opening if n <= warm else warm * opening + (n - warm) * strip[7]

    # The first sweep is above both marks. For a complete scan the
    # first excluded sweep is below both. Check this explicitly so
    # shorter prefixes of the same scan also give exact counts.
    s = -a
    peak = left[6][1]
    gain = left[6][2][1]
    r = peak // gain
    if n*s <= b + r*d:
        samples += _partial(n, a, b, d, left, gain, total)
        if right:
            samples += _partial(n, a, b, d, right, gain, total)
        return samples

    limit = (r + 1) * d
    if limit <= s:
        # At most one hit on each side. The sweeps flanking zero have
        # distances h//d and ceil((s-h)/d). Check the nearer one first.
        h = b % s
        other = s - h + d - 1
        if other < h:
            h, other = other, h
        if h >= limit:
            return samples
        drop = gain * (h // d)
        samples += peak - drop
        if right:
            peak2 = right[6][1]
            if peak2 > drop:
                samples += peak2 - drop
        if other < limit:
            drop = gain * (other // d)
            samples += peak - drop
            if right and peak2 > drop:
                samples += peak2 - drop
        return samples

    # Band k has floor((b+k*d)/s) - floor((b-(k+1)*d)/s) sweeps.
    # With d=q*s+t the regular part is q*(2*k+1), summing to q*r*r
    # over the inner bands. peak = 1 + gain*r.
    q, t = divmod(d, s)
    if right:
        peak2 = right[6][1]
        r2 = peak2 // gain
    if q:
        samples += q * ((peak + 1)*r + 1)
        if right:
            samples += q * ((peak2 + 1)*r2 + 1)
    if not t:
        return samples

    # The residual width is floor((h+k*t)/s) + floor((s-1-h+(k+1)*t)/s).
    # Evaluate all 33 k in parallel. For each numerator p < 34*s and
    # s <= 1061, rounding the reciprocal upward adds less than
    # 34*1061/2**26 < 1/s. Hence every floor is exact, even on a tip.
    # Each scaled numerator fits 32 bits, each quotient fits six.
    h = b % s
    inv = ((1 << 26) - 1) // s + 1
    ramp = _RAMP * (t * inv)
    bands = ((ramp + _ONES * (h * inv)) >> 26) & _SIX
    bands += ((ramp + _ONES * ((s - 1 - h + t) * inv)) >> 26) & _SIX

    # Lane r supplies the full band. Reduce the inner lanes by a divisor
    # of 2**32-1 to add them. Even 46 combined lanes sum to less than 65535.
    bits = r << 5
    outer = (bands >> bits) & 127
    inner = bands & ((1 << bits) - 1)
    if right:
        bits = r2 << 5
        outer += (bands >> bits) & 127
        inner += bands & ((1 << bits) - 1)
    return samples + outer + gain * (inner % 65535)
