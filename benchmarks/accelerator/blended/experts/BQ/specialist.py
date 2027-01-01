"""Signed beam moment from at most four evaluations of a floor primitive."""


def _potential(z, d, step):
    """F(z) - F(z-step) = floor(z/d), including negative z."""
    q = z // d
    # For step 1 the ordinary primitive is P = q*(2*z+2-d*(q+1))/2.
    # For step 2, P(z)-P(z-2) adds two consecutive floors. The first
    # exceeds the second by 1 exactly when d divides z. Since d is odd,
    # H = (q + (z & 1)) // 2 counts those crossings on this parity class,
    # i.e. H(z)-H(z-2) is that indicator. Use floor((P+H)/2).
    # The low bit is harmless at step 1. Here 2**step equals 2*step.
    return (q * (2*z + step + 1 - d*(q+1)) + (z & 1)) >> step


def solve(n, a, b, d, expr, total):
    if n < 2:
        return 0  # The only possible first notch for n = 1 is zero.
    _, plate, clip = expr[2]
    rest = plate[7]
    if type(rest) is int:
        square = last = rest
    else:
        square, last = rest[6], rest[7]
    if n <= 3:
        # No triangles yet. The final notch is -1. A single +1 at the
        # start, if present, cancels its clip and adds one square.
        return square - last if b >= d else -last - clip[7]

    step = -a
    outer = clip[6]
    moment = 0

    # The mark is strictly before n/2 and b = step*mark + remainder,
    # so b-step*n <= -b. When the starting notch is at least 2, the
    # support radius is strictly smaller. All support notches are full.
    # The numerator ranges for k and -k differ by 2*k*d, a multiple of
    # either step. Their counts match, so the lighter clips cancel.
    if b < 2*d:
        # Radius 1. Count +1 and -1 directly on a possibly truncated span.
        inner = clip[7]
        positive = (b-d)//step + 1 if b >= d else 0
        negative_start = b//step + 1
        negative_stop = (b+d)//step + 1
        if n <= negative_stop:
            # All nonzero moments lie at +/-1. The triangle cut is at or
            # before the mark and any disc cut is strictly after it.
            moment = (square+inner) * (positive + negative_start - n)
            if positive:
                moment += (plate[6]-square) * min(positive, -plate[5])
            if last != square:
                moment += (square-last) * (n+rest[5])
            return moment
        moment = (inner-outer) * (positive + negative_start - negative_stop)

    # Sum by parts. Each change in plate mass multiplies the potential
    # at its cut. The expression stores cut positions with negative signs.
    if b >= d:
        triangle = plate[6]
        moment += (triangle+outer) * _potential(b, d, step)
        moment += (square-triangle) * _potential(b+step*plate[5], d, step)
    if last != square:
        moment += (last-square) * _potential(b+step*rest[5], d, step)
    return moment - (last+outer) * _potential(b-step*n, d, step)
