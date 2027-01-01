"""Sum a graphics wipe by changes in squared contrast.

A displayed magnitude m above tolerance contributes the square of the
first charged level, then 2*k-1 for each further level k through m.
Count visible strips reaching each level instead of iterating frames.
At most 30 positive and 14 negative increments need individual treatment.
"""

from math import isqrt


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, wipe, mismatch = expr
    strips = wipe[7]
    limits = mismatch[7]
    if limits[2] == ">":
        top = -limits[5]
        limits = limits[7]
    else:
        top = b // d

    # The number of initial frames with y >= k is (base - k*d)//fall
    # when the crossing lies in the clip. Equality belongs to the prefix.
    fall = -a
    base = b + fall
    last = (base - n * fall) // d
    if last >= top:
        if n < strips:
            strips = n
        return top * top * strips * (2 * n - strips + 1) // 2

    # Even on frame 15 the requested level is at least 9. The opening
    # therefore finishes before the tolerance band or any negative charge.
    if n <= strips:
        full = last
        score = last * last * n * (n + 1) // 2
    else:
        full = (base - strips * fall) // d
        if full > top:
            full = top
        first = isqrt(-mismatch[5]) + 1
        if last >= first:
            low = last
            units = n * low * low
        else:
            low = first
            units = low * low * ((base - low * d) // fall)
            if last <= -first:
                # y <= -k excludes the prefix with y >= 1-k. Count the
                # deepest displayed shadow, then deduct excluded prefixes.
                bottom = limits[5]
                if -last < bottom:
                    bottom = -last
                before_dark = (base + (first - 1) * d) // fall
                units += n * bottom * bottom - first * first * before_dark
                for k in range(first, bottom):
                    units -= (2 * k + 1) * ((base + k * d) // fall)

        # Every positive prefix reaching full width loses the same triangular
        # number of strips. The associated increments sum to full squared.
        for k in range(low + 1, full + 1):
            units += (2 * k - 1) * ((base - k * d) // fall)
        score = units * strips - full * full * strips * (strips - 1) // 2

    # Above that level each prefix ends during the opening, so its strip
    # count is the triangular number of its unweighted frame count.
    for k in range(full + 1, top + 1):
        end = (base - k * d) // fall
        score += (2 * k - 1) * end * (end + 1) // 2
    return score
