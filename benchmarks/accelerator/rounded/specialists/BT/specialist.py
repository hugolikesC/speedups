"""Exact total area of mesh trimmed from widening mosaic panels."""

from math import gcd


def solve(n, a, b, d, c):
    # Width grows by 3..11 hundredths of a millimetre, less than a
    # column pitch d. The supplied c[1] and c[4] scale heights by a.
    if not n:
        return 0
    columns, start = divmod(b, d)
    rise = c[4]
    height = c[1] + columns * rise
    last = start + (n - 1) * a
    if last < d:
        return n * height * (start + last) // (2 * a)
    if last < 2*d:
        # One new column divides the trims into two progressions.
        split = (d - start + a - 1) // a
        cut = start + split*a
        before = height * split * (start + cut - a)
        after = (height + rise) * (n - split) * (cut + last - 2*d)
        return (before + after) // (2*a)

    # F(t) = t*(t-a) gives F(t+a)-F(t) = 2*a*t. Telescope the
    # height-weighted differences, retaining the two outer endpoints.
    changes, end = divmod(last, d)
    area = (height + changes*rise) * end * (end+a) - height * start * (start-a)

    # A transition from height H to H+rise and new trim t contributes
    # H*F(d+t) - (H+rise)*F(t) = H*d*(d-a) + t*(2*d*H + rise*(a-t)).
    area += d*(d-a) * changes * (2*height + (changes-1)*rise) // 2

    # Transition i has trim (start-(i+1)*d) mod a. Equal trims recur
    # at most eleven transitions apart, with heights in arithmetic order.
    period = a // gcd(d, a)
    full, tail = divmod(changes, period)
    # For k repeats, the sum of the first and last heights increases
    # by 2*rise per residue, except where k drops from full+1 to full.
    stride = d*rise
    count = full + 1
    weight = 2*d*height + full*period*stride + a*rise
    for i in range(min(period, changes)):
        if i == tail:
            count = full
            weight -= period*stride
        start = (start - d) % a
        area += count * start * (weight - rise*start)
        weight += 2*stride
    return area // (2*a*a)
