"""Hotel quotes for increasing tour sizes with a seasonal premium."""

from math import isqrt


def _rooms(stop, d):
    # Sum floor(i/d) for 0 <= i < stop. Each level k adds stop - k*d.
    levels = stop // d
    return levels * (2 * stop - d * (levels + 1)) // 2


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, charged, (_, dates, discount) = expr
    regular = dates[7]
    premium = dates[6] - regular

    # The slope is one. Shift dates into i = x + b so room thresholds
    # are multiples of d. Both integer roots are peak nights.
    root_sum = -dates[4]
    gap = isqrt(root_sum * root_sum - 4 * dates[5])
    first = b + (root_sum - gap) // 2
    after = first + gap + 1
    end = b + n
    # Also allow a shorter prefix of the same season.
    if after > end:
        after = end
        first = min(first, end)

    through_end = _rooms(end, d)
    bill = regular * (through_end - _rooms(b, d))
    bill += premium * (_rooms(after, d) - _rooms(first, d))

    # The bulk threshold exceeds the opening room count. The prefix
    # before it consists of complete blocks of d nights at each level.
    bulk = -discount[5]
    start = bulk * d
    if end <= start:
        return bill
    rebate = discount[6]
    bill -= rebate * (through_end - start * (bulk - 1) // 2)

    # Every waived room already qualified for the rebate. Remove its
    # remaining charge plus any premium on the overlap with peak dates.
    if charged != "y":
        waiver = -charged[5] * d
        if waiver < end:
            bill -= (end - waiver) * (regular - rebate)
            if waiver < after:
                bill -= (after - max(waiver, first)) * premium
    return bill
