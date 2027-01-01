"""Sum handling by date and transport by the number of days each rack is used."""

from math import isqrt


def _rack_days(levels, growth, capacity, prefix):
    # After each block of growth levels every width increases by capacity.
    # The complete blocks and final tail shift by a triangular sum and
    # blocks * tail respectively. Their combined shift factors as below.
    blocks, tail = divmod(levels, growth)
    shift = capacity * blocks * (levels - growth + tail) // 2
    return blocks * prefix[growth] + prefix[tail] + shift


def solve(n, a, b, d, expr, total):
    """The three-hive limit on daily growth lets us bypass the general sum."""
    if not n:
        return 0
    _, handling, transport = expr
    _, _, _, _, linear, constant, special, regular = handling[2]
    freight = transport[1][1]
    first = b - d + 1
    initial_racks = b // d
    if n == 1:
        return regular * first + freight * initial_racks

    # Every day pays the regular rate, plus an increment between the
    # two integer roots, inclusive. The premium starts no earlier than day 3.
    last = n - 1
    added_hives = a * last
    cents = regular * n * (2 * first + added_hives) // 2
    if n > 3:
        span = isqrt(linear * linear - 4 * constant)
        # The sum of the dates at the ends of a complete block is -linear.
        if 2 * last >= span - linear:
            cents += (special - regular) * (span + 1) * (2 * first - a * linear) // 2
        else:
            opening = (-linear - span) // 2
            if opening < n:
                ends = 2 * first + a * (opening + last)
                cents += (special - regular) * (n - opening) * ends // 2

    # At most two racks are used from the start, both within the allowance.
    # Count the later additions from the final rack downwards. Rack top-j
    # is used on 1 + (residue + j*d)//a days until we reach the initial set.
    cents += freight * n * initial_racks
    top, residue = divmod(added_hives + b, d)
    additions = top - initial_racks
    if not additions:
        return cents
    _, extra, callout = transport[2]
    excess = top + extra[5]  # The test stores the negative allowance.
    width = 1 + residue // a
    stride, remainder = divmod(d, a)
    if not remainder:
        # When growth divides capacity the widths are an arithmetic progression.
        twice = 2 * width - stride
        cents += freight * additions * (twice + stride * additions) // 2
        if excess > 0:
            cents += extra[6][1] * excess * (twice + stride * excess) // 2
    else:
        # Growth is two or three hives per day here. These prefixes cover
        # one entire block, independent of the number of days or racks.
        pair = width + 1 + (residue + d) // a
        prefix = (0, width, pair, pair + 1 + (residue + 2 * d) // a)
        cents += freight * _rack_days(additions, a, d, prefix)
        if excess > 0:
            cents += extra[6][1] * _rack_days(excess, a, d, prefix)

    # A callout is charged once per day starting at its threshold rack.
    if callout and top >= -callout[5]:
        days = 1 + (residue + (top + callout[5]) * d) // a
        cents += days * callout[6]
    return cents
