"""Sum the corrected fifth moment by pairing pixels about the strip centre."""


def total(start, stop, correction):
    n = stop - start
    if n <= 0:
        return 0

    # Write 2*x = centre + d. The offsets d run from 1-n to n-1 by twos.
    # Odd moments cancel. With w = n**2 - 1, the sums of d**2 and d**4
    # are n*w/3 and n*w*(3*w-4)/15. Both identities follow by adding the
    # two new endpoints at each increase from n to n+2, starting at 0 or 1.
    centre = start + stop - 1
    square = centre * centre
    w = n * n - 1

    # Expand (centre + d)**5 / 32 and (centre + d)**2 / 4, then collect
    # both sums over the common denominator 96. This also handles a centre
    # between pixels without rounding. The arithmetic count is independent of n.
    fifth = centre * (3 * square * square + w * (10 * square + 3 * w - 4))
    second = 8 * (3 * square + w)
    return n * (fifth + correction * second) // 96
